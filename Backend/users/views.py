import os

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.core.mail import send_mail
from django.utils import timezone
from datetime import timedelta
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from .models import LoginAttempt
from .throttles import LoginAnonThrottle
from .services.rbac import sync_legacy_role_membership
from .serializers import (
    LoginSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    RegisterSerializer,
)

User = get_user_model()


DEFAULT_LOGIN_LIMIT = 5
DEFAULT_LOGIN_WINDOW_SECONDS = 15 * 60  # 15 minutes


class RegisterView(APIView):
    """POST: crée un compte utilisateur."""

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        sync_legacy_role_membership(user)
        return Response(
            {"id": user.id, "email": user.email, "role": user.role},
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    """
    POST: login + génération JWT.

    - Si le compte est verrouillé: refus (423).
    - Limite de tentatives échouées: verrouille le compte et enregistre un audit (si disponible).
    """

    permission_classes = [permissions.AllowAny]
    throttle_classes = [LoginAnonThrottle]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"]
        password = serializer.validated_data["password"]
        requested_role = serializer.validated_data.get("role") or None

        user = User.objects.filter(email=email).first()
        ip = request.META.get("REMOTE_ADDR")

        if user and user.is_locked:
            return Response(
                {
                    "detail": "Compte verrouillé. Un admin doit le déverrouiller.",
                    "locked_at": user.locked_at,
                    "lock_reason": user.lock_reason,
                },
                status=status.HTTP_423_LOCKED,
            )

        if not user or not user.check_password(password):
            # Met à jour la tentative échouée (agrégat)
            limit = int(getattr(settings, "LOGIN_ATTEMPT_LIMIT", DEFAULT_LOGIN_LIMIT))
            window_seconds = int(
                getattr(settings, "LOGIN_LOCK_WINDOW_SECONDS", DEFAULT_LOGIN_WINDOW_SECONDS)
            )
            now = timezone.now()

            attempt, _ = LoginAttempt.objects.get_or_create(
                user=user,
                identifier=email,
                ip_address=ip,
                defaults={"attempt_count": 0},
            )

            # Réinitialise le compteur si la fenêtre est dépassée
            if attempt.last_attempt_at < now - timedelta(seconds=window_seconds):
                attempt.attempt_count = 0
                attempt.first_attempt_at = now

            attempt.attempt_count += 1
            attempt.last_attempt_at = now
            attempt.save(update_fields=["attempt_count", "last_attempt_at", "first_attempt_at"])

            if user:
                user.failed_attempts = (user.failed_attempts or 0) + 1
                user.save(update_fields=["failed_attempts"])

            if user and attempt.attempt_count >= limit:
                user.lock("Trop de tentatives de login échouées.")

                # Audit (si app admin prête)
                try:
                    from admin.models import AuditLog

                    AuditLog.objects.create(
                        event_type="account.locked",
                        actor=user,
                        target_user=user,
                        action="lock",
                        metadata={"identifier": email, "ip": ip, "attempts": attempt.attempt_count},
                    )
                except Exception:
                    pass

                return Response(
                    {"detail": "Compte verrouillé après trop d'essais."},
                    status=status.HTTP_423_LOCKED,
                )

            return Response(
                {"detail": "Identifiants invalides."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        # Permission check côté rôle (utile pour permettre à l'utilisateur de choisir son rôle côté UI)
        if requested_role and user.role != requested_role:
            return Response(
                {"detail": "Compte introuvable pour le rôle sélectionné."},
                status=status.HTTP_403_FORBIDDEN,
            )

        # Login OK => reset compteur
        LoginAttempt.objects.filter(user=user, identifier=email, ip_address=ip).delete()
        if user.failed_attempts:
            user.failed_attempts = 0
        # Trace de dernière connexion
        # Trace de dernière connexion
        user.last_login = timezone.now()
        user.save(update_fields=["last_login", "failed_attempts"])
        sync_legacy_role_membership(user)

        # Audit login (si app admin disponible)
        try:
            from admin.models import AuditLog

            AuditLog.objects.create(
                event_type="auth.login",
                actor=user,
                target_user=user,
                action="login",
                target_model="user",
                target_id=str(user.id),
                path=getattr(request, "path", ""),
                ip_address=str(ip or "")[:64],
                metadata={"role": user.role},
            )
        except Exception:
            pass

        refresh = RefreshToken.for_user(user)
        return Response(
            {"access": str(refresh.access_token), "refresh": str(refresh)},
            status=status.HTTP_200_OK,
        )


class LogoutView(APIView):
    """POST: journalise une déconnexion (token JWT côté client)."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        # Évite le log générique middleware; on crée un log dédié.
        request._audit_skip_default = True

        try:
            from admin.models import AuditLog

            AuditLog.objects.create(
                event_type="auth.logout",
                actor=request.user,
                target_user=request.user,
                action="logout",
                target_model="user",
                target_id=str(request.user.id),
                path=getattr(request, "path", ""),
                ip_address=str(request.META.get("REMOTE_ADDR", ""))[:64],
                metadata={"role": getattr(request.user, "role", "")},
            )
        except Exception:
            pass

        return Response({"detail": "Déconnexion enregistrée."}, status=status.HTTP_200_OK)


class PasswordResetRequestView(APIView):
    """POST: envoie un email de reset (MVP: token + uidb64 dans l'email)."""

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"]
        user = User.objects.filter(email=email).first()

        # Réponse identique pour éviter l'énumération
        if not user:
            return Response({"detail": "Si le compte existe, un email a été envoyé."})

        generator = PasswordResetTokenGenerator()
        uidb64 = urlsafe_base64_encode(force_bytes(user.pk))
        token = generator.make_token(user)

        frontend_reset_url = getattr(settings, "FRONTEND_PASSWORD_RESET_URL", "")
        if not frontend_reset_url:
            frontend_reset_url = os.environ.get(
                "FRONTEND_PASSWORD_RESET_URL", "http://localhost:3000/reset"
            )

        confirm_link = f"{frontend_reset_url}?uidb64={uidb64}&token={token}"
        send_mail(
            subject="Profolio - Réinitialisation du mot de passe",
            message=(
                "Bonjour,\n\n"
                "Réinitialisez votre mot de passe via ce lien:\n"
                f"{confirm_link}\n\n"
                "Si vous n'êtes pas à l'origine de cette demande, ignorez cet email.\n"
            ),
            from_email=getattr(settings, "DEFAULT_FROM_EMAIL", "no-reply@profolio.local"),
            recipient_list=[email],
            fail_silently=True,
        )
        return Response({"detail": "Si le compte existe, un email a été envoyé."})


class PasswordResetConfirmView(APIView):
    """POST: confirme la réinitialisation et met à jour le mot de passe."""

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({"detail": "Mot de passe mis à jour."}, status=status.HTTP_200_OK)


class RequestUnlockView(APIView):
    """
    POST: l'utilisateur demande le déverrouillage de son compte.

    - l'admin validera via l'app `admin`.
    """

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        if not request.user or not request.user.is_authenticated:
            return Response({"detail": "Authentification requise."}, status=status.HTTP_401_UNAUTHORIZED)

        from admin.models import UnlockRequest

        if not request.user.is_locked:
            return Response({"detail": "Votre compte n'est pas verrouillé."}, status=status.HTTP_400_BAD_REQUEST)

        req, created = UnlockRequest.objects.get_or_create(
            user=request.user,
            status="pending",
            defaults={"reason": request.data.get("reason", "Déverrouillage demandé.")},
        )
        if not created and request.data.get("reason"):
            req.reason = request.data["reason"]
            req.save(update_fields=["reason"])

        return Response(
            {"id": req.id, "status": req.status},
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class MeView(APIView):
    """GET: profil utilisateur courant (snapshot frontend)."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        return Response(
            {
                "id": user.id,
                "email": user.email,
                "username": user.username,
                "role": user.role,
                "roles": list(user.roles.values_list("name", flat=True)),
                "is_locked": user.is_locked,
                "failed_attempts": user.failed_attempts,
            },
            status=status.HTTP_200_OK,
        )
