from rest_framework import serializers

from admin.models import Template
from users.services.rbac import has_permission

from .models import Portfolio, PortfolioLink, PortfolioProject, PortfolioSkill


class PortfolioProjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = PortfolioProject
        fields = ("id", "order", "name", "description", "link")


class PortfolioSkillSerializer(serializers.ModelSerializer):
    class Meta:
        model = PortfolioSkill
        fields = ("id", "order", "name", "level")


class PortfolioLinkSerializer(serializers.ModelSerializer):
    class Meta:
        model = PortfolioLink
        fields = ("id", "order", "label", "url")


class PortfolioSerializer(serializers.ModelSerializer):
    """Portfolio + sections (projects/skills/links)."""

    template = serializers.PrimaryKeyRelatedField(queryset=Template.objects.filter(category="portfolio"))

    projects = PortfolioProjectSerializer(many=True, required=False)
    skills = PortfolioSkillSerializer(many=True, required=False)
    links = PortfolioLinkSerializer(many=True, required=False)

    class Meta:
        model = Portfolio
        fields = (
            "id",
            "user",
            "title",
            "headline",
            "about",
            "website",
            "template",
            "is_default",
            "projects",
            "skills",
            "links",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("user", "created_at", "updated_at")

    def validate_template(self, value: Template):
        request = self.context.get("request")
        if not value.is_active:
            raise serializers.ValidationError("Template inactif.")

        if value.tier == Template.Tier.PREMIUM:
            if not request or not request.user.is_authenticated:
                raise serializers.ValidationError("Authentification requise pour un template premium.")
            if not has_permission(request.user, "template.use_premium"):
                raise serializers.ValidationError("Template premium réservé aux comptes premium.")

        if value.category != Template.Category.PORTFOLIO:
            raise serializers.ValidationError("Template invalide pour portfolio.")

        return value

    def _set_default_if_needed(self, user, instance: Portfolio | None, is_default: bool):
        if is_default:
            Portfolio.objects.filter(user=user).exclude(pk=getattr(instance, "pk", None)).update(
                is_default=False
            )

    def create(self, validated_data):
        projects = validated_data.pop("projects", [])
        skills = validated_data.pop("skills", [])
        links = validated_data.pop("links", [])

        request = self.context.get("request")
        user = request.user

        self._set_default_if_needed(user, None, validated_data.get("is_default", False))
        portfolio = Portfolio.objects.create(user=user, **validated_data)

        for item in projects:
            PortfolioProject.objects.create(portfolio=portfolio, **item)
        for item in skills:
            PortfolioSkill.objects.create(portfolio=portfolio, **item)
        for item in links:
            PortfolioLink.objects.create(portfolio=portfolio, **item)

        return portfolio

    def update(self, instance, validated_data):
        projects = validated_data.pop("projects", None)
        skills = validated_data.pop("skills", None)
        links = validated_data.pop("links", None)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        self._set_default_if_needed(instance.user, instance, validated_data.get("is_default", instance.is_default))
        instance.save()

        if projects is not None:
            instance.projects.all().delete()
            for item in projects:
                PortfolioProject.objects.create(portfolio=instance, **item)
        if skills is not None:
            instance.skills.all().delete()
            for item in skills:
                PortfolioSkill.objects.create(portfolio=instance, **item)
        if links is not None:
            instance.links.all().delete()
            for item in links:
                PortfolioLink.objects.create(portfolio=instance, **item)

        return instance

