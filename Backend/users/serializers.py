from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode

from rest_framework import serializers

User = get_user_model()
from .models import Permission, Role, UserRole


class RegisterSerializer(serializers.ModelSerializer):
    """
    Inscription utilisateur.

    - Par défaut, le backend crée un compte avec le rôle `USER`.
    - Pour demander `ADMIN` ou `SUPER_ADMIN`, il faut un `invite_code` valide.
    - Le backend renvoie directement le compte créé (pas de confirmation email en MVP).
    """

    password = serializers.CharField(write_only=True, min_length=8)
    password_confirm = serializers.CharField(write_only=True, min_length=8)
    requested_role = serializers.ChoiceField(
        choices=[
            (UserRole.USER, UserRole.USER),
            (UserRole.ADMIN, UserRole.ADMIN),
            (UserRole.SUPER_ADMIN, UserRole.SUPER_ADMIN),
        ],
        required=False,
        default=UserRole.USER,
    )
    invite_code = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = User
        fields = ("email", "username", "password", "password_confirm", "requested_role", "invite_code")

    def validate(self, attrs):
        if attrs["password"] != attrs["password_confirm"]:
            raise serializers.ValidationError({"password_confirm": "Les mots de passe ne correspondent pas."})

        requested_role = attrs.get("requested_role") or UserRole.USER
        invite_code = (attrs.get("invite_code") or "").strip()

        if requested_role in {UserRole.ADMIN, UserRole.SUPER_ADMIN}:
            # settings via environment variables (lues côté Django settings)
            from django.conf import settings

            admin_invite = getattr(settings, "ADMIN_INVITE_CODE", "")
            superadmin_invite = getattr(settings, "SUPERADMIN_INVITE_CODE", "")

            expected = admin_invite if requested_role == UserRole.ADMIN else superadmin_invite
            if not expected or invite_code != expected:
                role_label = "admin" if requested_role == UserRole.ADMIN else "super_admin"
                raise serializers.ValidationError(
                    {"invite_code": f"Code d'invitation invalide pour le rôle {role_label}."}
                )
        else:
            # Pour USER/PREMIUM: invite_code ignoré.
            attrs["invite_code"] = invite_code
        return attrs

    def validate_email(self, value: str):
        # DRF/DB peut renvoyer des messages anglais sur les contraintes d'unicité.
        # Ici on force un message en français.
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("Cet email est déjà utilisé. Essayez avec un autre email.")
        return value

    def create(self, validated_data):
        validated_data.pop("password_confirm", None)
        requested_role = validated_data.pop("requested_role", UserRole.USER)
        validated_data.pop("invite_code", None)
        password = validated_data.pop("password")
        email = validated_data.get("email")
        username = validated_data.get("username", "")
        user = User.objects.create_user(email=email, password=password, username=username, role=requested_role)
        return user


class LoginSerializer(serializers.Serializer):
    """Schéma de login pour génération JWT."""

    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
    role = serializers.ChoiceField(
        choices=[
            (UserRole.USER, UserRole.USER),
            (UserRole.ADMIN, UserRole.ADMIN),
            (UserRole.SUPER_ADMIN, UserRole.SUPER_ADMIN),
        ],
        required=False,
    )


class PasswordResetRequestSerializer(serializers.Serializer):
    """Demande de reset mot de passe via email."""

    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    """Confirmation du reset (uidb64 + token + nouveau mot de passe)."""

    uidb64 = serializers.CharField()
    token = serializers.CharField()
    new_password = serializers.CharField(min_length=8, write_only=True)

    def validate(self, attrs):
        uidb64 = attrs.get("uidb64")
        token = attrs.get("token")
        new_password = attrs.get("new_password")

        if not uidb64 or not token or not new_password:
            raise serializers.ValidationError("Champs requis manquants.")

        try:
            uid = force_str(urlsafe_base64_decode(uidb64))
            user = User.objects.get(pk=uid)
        except Exception:
            raise serializers.ValidationError({"uidb64": "UID invalide."})

        generator = PasswordResetTokenGenerator()
        if not generator.check_token(user, token):
            raise serializers.ValidationError({"token": "Token invalide ou expiré."})

        attrs["user"] = user
        return attrs

    def save(self, **kwargs):
        user = self.validated_data["user"]
        new_password = self.validated_data["new_password"]
        user.set_password(new_password)
        user.save(update_fields=["password"])
        return user


def make_password_reset_token(user: User) -> str:
    """Génère un token de reset (utilitaire pour endpoint request)."""

    generator = PasswordResetTokenGenerator()
    uidb64 = urlsafe_base64_encode(force_bytes(user.pk))
    token = generator.make_token(user)
    return f"{uidb64}:{token}"


class RoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Role
        fields = ("id", "name", "description")


class PermissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Permission
        fields = ("id", "code", "description")

