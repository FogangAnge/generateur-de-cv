from rest_framework import serializers

from admin.models import Template
from users.services.rbac import has_permission

from .models import CV, Education, Experience, Interest, Language, Project, Skill, Tool


class ExperienceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Experience
        fields = (
            "id",
            "order",
            "company",
            "role",
            "location",
            "start_date",
            "end_date",
            "description",
        )


class SkillSerializer(serializers.ModelSerializer):
    class Meta:
        model = Skill
        fields = ("id", "order", "name", "level")


class EducationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Education
        fields = (
            "id",
            "order",
            "school",
            "degree",
            "field_of_study",
            "start_date",
            "end_date",
            "description",
        )


class ProjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Project
        fields = ("id", "order", "name", "description", "link")


class ToolSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tool
        fields = ("id", "order", "name", "level")


class LanguageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Language
        fields = ("id", "order", "name", "level")


class InterestSerializer(serializers.ModelSerializer):
    class Meta:
        model = Interest
        fields = ("id", "order", "name")


class CVSerializer(serializers.ModelSerializer):
    """
    Serializer CV + sections.

    - POST/PUT/PATCH attend les listes `experiences/skills/educations/projects`.
    - On remplace (MVP) les items liés à chaque update complète.
    """

    template = serializers.PrimaryKeyRelatedField(queryset=Template.objects.filter(category="cv"))

    experiences = ExperienceSerializer(many=True, required=False)
    skills = SkillSerializer(many=True, required=False)
    educations = EducationSerializer(many=True, required=False)
    projects = ProjectSerializer(many=True, required=False)
    tools = ToolSerializer(many=True, required=False)
    languages = LanguageSerializer(many=True, required=False)
    interests = InterestSerializer(many=True, required=False)

    class Meta:
        model = CV
        fields = (
            "id",
            "user",
            "title",
            "summary",
            "full_name",
            "headline",
            "photo",
            "sections_order",
            "template",
            "is_default",
            "experiences",
            "skills",
            "educations",
            "projects",
            "tools",
            "languages",
            "interests",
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

        if value.category != Template.Category.CV:
            raise serializers.ValidationError("Template invalide pour CV.")

        return value

    def _set_default_if_needed(self, user, instance: CV | None, is_default: bool):
        if is_default:
            CV.objects.filter(user=user).exclude(pk=getattr(instance, "pk", None)).update(is_default=False)

    def create(self, validated_data):
        experiences = validated_data.pop("experiences", [])
        skills = validated_data.pop("skills", [])
        educations = validated_data.pop("educations", [])
        projects = validated_data.pop("projects", [])
        tools = validated_data.pop("tools", [])
        languages = validated_data.pop("languages", [])
        interests = validated_data.pop("interests", [])

        request = self.context.get("request")
        user = request.user

        self._set_default_if_needed(user, None, validated_data.get("is_default", False))

        cv = CV.objects.create(user=user, **validated_data)

        for item in experiences:
            Experience.objects.create(cv=cv, **item)
        for item in skills:
            Skill.objects.create(cv=cv, **item)
        for item in educations:
            Education.objects.create(cv=cv, **item)
        for item in projects:
            Project.objects.create(cv=cv, **item)

        for item in tools:
            Tool.objects.create(cv=cv, **item)
        for item in languages:
            Language.objects.create(cv=cv, **item)
        for item in interests:
            Interest.objects.create(cv=cv, **item)

        return cv

    def update(self, instance, validated_data):
        experiences = validated_data.pop("experiences", None)
        skills = validated_data.pop("skills", None)
        educations = validated_data.pop("educations", None)
        projects = validated_data.pop("projects", None)
        tools = validated_data.pop("tools", None)
        languages = validated_data.pop("languages", None)
        interests = validated_data.pop("interests", None)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        self._set_default_if_needed(instance.user, instance, validated_data.get("is_default", instance.is_default))
        instance.save()

        # MVP: si l'utilisateur envoie la liste, on remplace (delete + recreate).
        if experiences is not None:
            instance.experiences.all().delete()
            for item in experiences:
                Experience.objects.create(cv=instance, **item)
        if skills is not None:
            instance.skills.all().delete()
            for item in skills:
                Skill.objects.create(cv=instance, **item)
        if educations is not None:
            instance.educations.all().delete()
            for item in educations:
                Education.objects.create(cv=instance, **item)
        if projects is not None:
            instance.projects.all().delete()
            for item in projects:
                Project.objects.create(cv=instance, **item)

        if tools is not None:
            instance.tools.all().delete()
            for item in tools:
                Tool.objects.create(cv=instance, **item)

        if languages is not None:
            instance.languages.all().delete()
            for item in languages:
                Language.objects.create(cv=instance, **item)

        if interests is not None:
            instance.interests.all().delete()
            for item in interests:
                Interest.objects.create(cv=instance, **item)

        return instance

