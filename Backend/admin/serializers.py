from django.contrib.auth import get_user_model
from rest_framework import serializers

from cv.models import CV
from payments.models import Transaction
from portfolio.models import Portfolio

from .models import AuditLog, Template, UnlockRequest
from users.models import UserRole

User = get_user_model()


class AuditLogSerializer(serializers.ModelSerializer):
    """Sérialiseur lecture des logs d'audit (admin)."""

    actor = serializers.SerializerMethodField()
    target_user = serializers.SerializerMethodField()

    class Meta:
        model = AuditLog
        fields = (
            "id",
            "created_at",
            "event_type",
            "action",
            "actor",
            "target_user",
            "target_model",
            "target_id",
            "path",
            "ip_address",
            "metadata",
        )

    def get_actor(self, obj):
        if not obj.actor:
            return None
        return {"id": obj.actor_id, "email": getattr(obj.actor, "email", None), "role": obj.actor.role}

    def get_target_user(self, obj):
        if not obj.target_user:
            return None
        return {
            "id": obj.target_user_id,
            "email": getattr(obj.target_user, "email", None),
            "role": obj.target_user.role,
        }


class UnlockRequestSerializer(serializers.ModelSerializer):
    """Sérialiseur demande de déverrouillage (list + décisions admin)."""

    user_email = serializers.ReadOnlyField(source="user.email")

    class Meta:
        model = UnlockRequest
        fields = (
            "id",
            "user",
            "user_email",
            "status",
            "reason",
            "requested_at",
            "decided_at",
            "decision_note",
            "decided_by",
        )
        read_only_fields = ("decided_at", "decided_by", "status")


class UnlockDecisionSerializer(serializers.Serializer):
    """Payload pour approuver / rejeter une demande."""

    decision_note = serializers.CharField(required=False, allow_blank=True, max_length=2000)


class TemplateSerializer(serializers.ModelSerializer):
    """Sérialiseur pour templates (CV et portfolio)."""

    class Meta:
        model = Template
        fields = (
            "id",
            "name",
            "category",
            "tier",
            "is_active",
            "config",
            "preview_image",
            "template_file",
            "created_at",
            "updated_at",
        )


class UserListSerializer(serializers.ModelSerializer):
    """Sérialiseur minimal pour la liste des utilisateurs (admin)."""

    class Meta:
        model = User
        fields = (
            "id",
            "email",
            "username",
            "role",
            "is_locked",
            "failed_attempts",
            "locked_at",
            "lock_reason",
        )


class UserRoleUpdateSerializer(serializers.Serializer):
    """Payload pour mise à jour du rôle (admin/super-admin)."""

    role = serializers.ChoiceField(choices=UserRole.choices)


class CVListSerializer(serializers.ModelSerializer):
    user_email = serializers.ReadOnlyField(source="user.email")
    template_tier = serializers.ReadOnlyField(source="template.tier")

    class Meta:
        model = CV
        fields = ("id", "title", "user_email", "template_tier", "is_default", "updated_at")


class PortfolioListSerializer(serializers.ModelSerializer):
    user_email = serializers.ReadOnlyField(source="user.email")
    template_tier = serializers.ReadOnlyField(source="template.tier")

    class Meta:
        model = Portfolio
        fields = ("id", "title", "user_email", "template_tier", "is_default", "updated_at")


class TransactionListSerializer(serializers.ModelSerializer):
    user_email = serializers.ReadOnlyField(source="user.email")

    class Meta:
        model = Transaction
        fields = (
            "id",
            "provider",
            "external_id",
            "user_email",
            "amount",
            "currency",
            "plan",
            "status",
            "created_at",
        )


class LockUnlockSerializer(serializers.Serializer):
    """Payload optionnel pour lock/unlock."""

    reason = serializers.CharField(required=False, allow_blank=True, max_length=255)
