import base64
import hashlib
import hmac
import json
import urllib.parse
import urllib.request
from urllib.error import HTTPError, URLError

from django.conf import settings
from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404

from decimal import Decimal

from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from admin.models import AuditLog
from .models import PaymentNotification, Transaction
from .serializers import (
    PaymentNotificationSerializer,
    PaymentValidateSerializer,
    TransactionSerializer,
)

User = get_user_model()


def _verify_signature(secret: str, body: bytes, provided_signature: str) -> bool:
    """
    Vérification signature (MVP).

    Note: en production, chaque provider doit être vérifié avec sa méthode officielle.
    """

    if not secret or not provided_signature:
        return False

    digest = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).digest()
    expected_b64 = base64.b64encode(digest).decode("utf-8")
    expected_hex = digest.hex()

    provided = str(provided_signature or "").strip()
    if not provided:
        return False

    # Certains providers préfixent la signature (ex: "v1=...","sha256:...").
    if "=" in provided:
        provided = provided.split("=").pop().strip()
    if ":" in provided:
        provided = provided.split(":").pop().strip()

    provided_clean = provided.replace(" ", "")
    return hmac.compare_digest(provided_clean, expected_b64) or hmac.compare_digest(
        provided_clean.lower(), expected_hex.lower()
    )


def _get_any_header(request, candidates: list[str]) -> str:
    for name in candidates:
        v = request.headers.get(name)
        if v:
            return v
    return ""


def _paypal_api_base_url(mode: str) -> str:
    mode = (mode or "").lower()
    if mode in {"live", "production"}:
        return "https://api-m.paypal.com"
    return "https://api-m.sandbox.paypal.com"


def _paypal_get_access_token() -> str:
    client_id = getattr(settings, "PAYPAL_CLIENT_ID", "") or ""
    client_secret = getattr(settings, "PAYPAL_CLIENT_SECRET", "") or ""
    if not client_id or not client_secret:
        return ""

    auth = base64.b64encode(f"{client_id}:{client_secret}".encode("utf-8")).decode("utf-8")
    base_url = _paypal_api_base_url(getattr(settings, "PAYPAL_MODE", "sandbox"))
    token_url = f"{base_url}/v1/oauth2/token"

    data = urllib.parse.urlencode({"grant_type": "client_credentials"}).encode("utf-8")
    req = urllib.request.Request(
        token_url,
        data=data,
        headers={
            "Authorization": f"Basic {auth}",
            "Content-Type": "application/x-www-form-urlencoded",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
            return payload.get("access_token") or ""
    except (HTTPError, URLError, json.JSONDecodeError):
        return ""


def _paypal_verify_webhook_signature(
    *,
    transmission_id: str,
    transmission_sig: str,
    cert_url: str,
    auth_algo: str,
    webhook_id: str,
    webhook_event: dict,
) -> bool:
    if not all([transmission_id, transmission_sig, cert_url, auth_algo, webhook_id]):
        return False

    access_token = _paypal_get_access_token()
    if not access_token:
        return False

    base_url = _paypal_api_base_url(getattr(settings, "PAYPAL_MODE", "sandbox"))
    verify_url = f"{base_url}/v1/notifications/verify-webhook-signature"

    body = {
        "auth_algo": auth_algo,
        "cert_url": cert_url,
        "transmission_id": transmission_id,
        "transmission_sig": transmission_sig,
        "webhook_id": webhook_id,
        "webhook_event": webhook_event,
    }

    req = urllib.request.Request(
        verify_url,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
            return payload.get("verification_status") == "SUCCESS"
    except (HTTPError, URLError, json.JSONDecodeError):
        return False


class PaymentValidateView(APIView):
    """
    POST: validation paiement et déblocage premium.

    MVP: accepte un payload du frontend (démo). En production, utiliser des webhooks.
    """

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        request._audit_skip_default = True
        serializer = PaymentValidateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        provider = serializer.validated_data["provider"]
        external_id = serializer.validated_data["external_id"]
        user_id = serializer.validated_data["user_id"]
        amount = serializer.validated_data["amount"]
        currency = serializer.validated_data["currency"]
        signature = serializer.validated_data.get("signature") or ""
        provider_payload = serializer.validated_data.get("provider_payload") or {}

        user = get_object_or_404(User, pk=user_id)

        # Sécurité MVP: le user ne peut valider que son propre paiement.
        # (admin/super-admin autorisés uniquement)
        actor_role = getattr(request.user, "role", None)
        if request.user.id != user.id and actor_role not in {"admin", "super_admin"}:
            return Response(
                {"detail": "Permission refusée."},
                status=status.HTTP_403_FORBIDDEN,
            )

        # Secrets par provider (configure via settings/env).
        secrets_map = getattr(settings, "PAYMENTS_SECRETS", {}) or {}
        secret = secrets_map.get(provider, "")
        if not secret:
            secret = getattr(settings, f"PAYMENT_SECRET_{provider.upper()}", "")

        ok = _verify_signature(secret, request.body, signature)

        tx, _ = Transaction.objects.get_or_create(
            provider=provider,
            external_id=external_id,
            defaults={
                "user": user,
                "amount": amount,
                "currency": currency,
                "plan": "premium",
                "provider_payload": provider_payload,
            },
        )

        tx.user = user
        tx.amount = amount
        tx.currency = currency
        tx.provider_payload = provider_payload

        if not ok:
            tx.status = Transaction.Status.FAILED
            tx.save(update_fields=["user", "amount", "currency", "provider_payload", "status"])

            notification = PaymentNotification.objects.create(
                user=user,
                transaction=tx,
                type=PaymentNotification.Type.FAILED,
                message="Paiement refusé / signature invalide.",
            )
            AuditLog.objects.create(
                event_type="payment.failed",
                actor=request.user,
                target_user=user,
                action="validate",
                metadata={"provider": provider, "external_id": external_id},
            )
            return Response(
                {
                    "detail": "Signature invalide.",
                    "notification": PaymentNotificationSerializer(notification).data,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Succès
        tx.status = Transaction.Status.SUCCESS
        tx.save(update_fields=["user", "amount", "currency", "provider_payload", "status"])

        if user.role != "premium":
            user.role = "premium"
            user.save(update_fields=["role"])

        notification = PaymentNotification.objects.create(
            user=user,
            transaction=tx,
            type=PaymentNotification.Type.SUCCESS,
            message="Paiement confirmé. Premium débloqué.",
        )

        AuditLog.objects.create(
            event_type="payment.success",
            actor=request.user,
            target_user=user,
            action="validate",
            metadata={
                "provider": provider,
                "external_id": external_id,
                "amount": str(amount),
            },
        )

        return Response(
            {
                "detail": "Paiement validé.",
                "transaction": TransactionSerializer(tx).data,
                "notification": PaymentNotificationSerializer(notification).data,
            },
            status=status.HTTP_200_OK,
        )


class PaymentNotificationsUnreadView(APIView):
    """GET: notifications unread pour le frontend."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        qs = PaymentNotification.objects.filter(
            user=request.user, status=PaymentNotification.Status.UNREAD
        ).order_by("-created_at")
        serializer = PaymentNotificationSerializer(qs, many=True)
        return Response(serializer.data)


class PaymentNotificationMarkReadView(APIView):
    """POST: marque une notification comme lue."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk: int):
        notification = get_object_or_404(
            PaymentNotification, pk=pk, user=request.user
        )
        notification.mark_read()
        return Response({"detail": "Notification marquée comme lue."})


class StripeWebhookView(APIView):
    """
    POST: webhook Stripe (structure).

    Vérification signature conforme via SDK Stripe.
    """

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        request._audit_skip_default = True
        webhook_secret = getattr(settings, "STRIPE_WEBHOOK_SECRET", "") or ""
        signature_header = request.headers.get("Stripe-Signature", "") or ""
        if not webhook_secret:
            return Response({"detail": "Webhook Stripe non configuré."}, status=status.HTTP_400_BAD_REQUEST)

        # Import local : évite une erreur de startup si le package n'est pas installé.
        import stripe

        try:
            event = stripe.Webhook.construct_event(request.body, signature_header, webhook_secret)
        except Exception:
            return Response({"detail": "Signature webhook Stripe invalide."}, status=status.HTTP_400_BAD_REQUEST)

        event_type = event.get("type")
        obj = (event.get("data") or {}).get("object") or {}
        metadata = obj.get("metadata") or {}

        user_id = metadata.get("user_id") or metadata.get("profolio_user_id")
        if not user_id:
            # On ignore l'event si metadata manquante.
            return Response({"detail": "user_id manquant dans metadata."}, status=status.HTTP_400_BAD_REQUEST)

        external_id = str(obj.get("id") or event.get("id") or "stripe-event")

        # Amount:
        # - PaymentIntent: `amount` (cents)
        # - CheckoutSession: `amount_total` (cents)
        raw_amount = obj.get("amount") or obj.get("amount_total") or 0
        currency = (obj.get("currency") or "USD").upper()

        amount_decimal = Decimal(raw_amount) / Decimal(100) if raw_amount else Decimal("0.00")

        plan = metadata.get("plan") or "premium"

        user = get_object_or_404(User, pk=user_id)

        tx, _ = Transaction.objects.get_or_create(
            provider=Transaction.Provider.STRIPE,
            external_id=external_id,
            defaults={
                "user": user,
                "amount": amount_decimal,
                "currency": currency,
                "plan": plan,
                "provider_payload": {"event_type": event_type, "object": obj},
            },
        )

        tx.user = user
        tx.amount = amount_decimal
        tx.currency = currency
        tx.plan = plan
        tx.provider_payload = {"event_type": event_type, "object": obj}
        tx.status = Transaction.Status.SUCCESS
        tx.save(update_fields=["user", "amount", "currency", "plan", "provider_payload", "status"])

        if user.role != "premium":
            user.role = "premium"
            user.save(update_fields=["role"])

        notification = PaymentNotification.objects.create(
            user=user,
            transaction=tx,
            type=PaymentNotification.Type.SUCCESS,
            message="Stripe: paiement confirmé (webhook).",
        )

        AuditLog.objects.create(
            event_type="payment.success",
            actor=None,
            target_user=user,
            action="stripe_webhook",
            metadata={"external_id": external_id, "event_type": event_type},
        )

        return Response(
            {
                "detail": "Webhook Stripe traité.",
                "notification": PaymentNotificationSerializer(notification).data,
            },
            status=status.HTTP_200_OK,
        )


class PaypalWebhookView(APIView):
    """POST: webhook PayPal (structure)."""

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        request._audit_skip_default = True

        # WEBHOOK event (JSON)
        payload = request.data or {}

        # 1) Vérification officielle Webhooks v2 via API PayPal (recommandé).
        webhook_id = getattr(settings, "PAYPAL_WEBHOOK_ID", "") or ""
        transmission_id = _get_any_header(
            request, ["PayPal-Transmission-Id", "PAYPAL-TRANSMISSION-ID", "payPal-transmission-id"]
        )
        transmission_sig = _get_any_header(
            request, ["PayPal-Transmission-Sig", "PAYPAL-TRANSMISSION-SIG", "payPal-transmission-sig"]
        )
        cert_url = _get_any_header(
            request, ["PayPal-Cert-Url", "PAYPAL-CERT-URL", "payPal-cert-url"]
        )
        auth_algo = _get_any_header(
            request, ["PayPal-Auth-Algo", "PAYPAL-AUTH-ALGO", "payPal-auth-algo"]
        )

        ok = False
        if webhook_id and transmission_id and transmission_sig and cert_url and auth_algo:
            ok = _paypal_verify_webhook_signature(
                transmission_id=transmission_id,
                transmission_sig=transmission_sig,
                cert_url=cert_url,
                auth_algo=auth_algo,
                webhook_id=webhook_id,
                webhook_event=payload if isinstance(payload, dict) else {},
            )

        # 2) Fallback MVP HMAC (si headers v2 non présents).
        if not ok:
            webhook_secret = getattr(settings, "PAYPAL_WEBHOOK_SECRET", "") or ""
            signature_header = _get_any_header(request, ["X-PAYPAL-SIGNATURE"])
            if webhook_secret and signature_header:
                ok = _verify_signature(webhook_secret, request.body, signature_header)

        if not ok:
            return Response(
                {"detail": "Signature PayPal invalide."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        external_id = str(
            payload.get("id")
            or (payload.get("resource") or {}).get("id")
            or "paypal-webhook"
        )

        # Extraction user_id / plan (PayPal ne transmet pas forcément metadata).
        user_id = None
        plan = "premium"

        metadata = payload.get("metadata") if isinstance(payload.get("metadata"), dict) else {}
        if metadata:
            user_id = metadata.get("user_id") or user_id
            plan = metadata.get("plan") or plan

        resource = payload.get("resource") if isinstance(payload.get("resource"), dict) else {}
        custom_id = resource.get("custom_id") or resource.get("custom") or resource.get("user_id") or None
        if custom_id and not user_id:
            user_id = custom_id

        # Support "user_id=12;plan=premium" (ou "user_id=12&plan=premium")
        if isinstance(user_id, str) and (("user_id=" in user_id) or ("plan=" in user_id)):
            parts = [p.strip() for p in user_id.replace(";", "&").split("&") if p.strip()]
            for part in parts:
                if part.startswith("user_id="):
                    user_id = part.split("=", 1)[-1] or user_id
                if part.startswith("plan="):
                    plan = part.split("=", 1)[-1] or plan

        # Si custom_id n'est pas du format clé=valeur, on tente juste de parser en id numérique.
        if isinstance(user_id, str) and user_id.isdigit():
            user_id = int(user_id)

        if not user_id:
            return Response(
                {"detail": "user_id manquant dans metadata/custom_id (à configurer)."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = get_object_or_404(User, pk=int(user_id))

        # Amount / currency: tentative selon structures PayPal.
        raw_amount = payload.get("amount") or payload.get("amount_total") or None
        resource_amount = (resource.get("amount") or {}) if isinstance(resource.get("amount"), dict) else {}
        if raw_amount is None and resource_amount:
            raw_amount = resource_amount.get("value") or None

        currency = (
            payload.get("currency")
            or resource_amount.get("currency_code")
            or "USD"
        )
        currency = str(currency).upper()

        # Si raw_amount est déjà décimal (string), on le convertit directement.
        try:
            amount_decimal = Decimal(str(raw_amount)) if raw_amount is not None else Decimal("0.00")
        except Exception:
            amount_decimal = Decimal("0.00")

        tx, _ = Transaction.objects.get_or_create(
            provider=Transaction.Provider.PAYPAL,
            external_id=external_id,
            defaults={
                "user": user,
                "amount": amount_decimal,
                "currency": currency,
                "plan": plan,
                "provider_payload": payload,
            },
        )
        tx.user = user
        tx.amount = amount_decimal
        tx.currency = currency
        tx.plan = plan
        tx.provider_payload = payload
        tx.status = Transaction.Status.SUCCESS
        tx.save(update_fields=["user", "amount", "currency", "plan", "provider_payload", "status"])

        if user.role != "premium":
            user.role = "premium"
            user.save(update_fields=["role"])

        notification = PaymentNotification.objects.create(
            user=user,
            transaction=tx,
            type=PaymentNotification.Type.SUCCESS,
            message="PayPal: paiement confirmé (webhook).",
        )

        AuditLog.objects.create(
            event_type="payment.success",
            actor=None,
            target_user=user,
            action="paypal_webhook",
            metadata={"external_id": external_id},
        )

        return Response(
            {"detail": "Webhook PayPal traité.", "notification": PaymentNotificationSerializer(notification).data},
            status=status.HTTP_200_OK,
        )


class MobileMoneyWebhookView(APIView):
    """POST: webhook Mobile Money (structure)."""

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        request._audit_skip_default = True
        webhook_secret = getattr(settings, "MOBILE_MONEY_WEBHOOK_SECRET", "")
        signature_header = _get_any_header(
            request,
            [
                "X-MOBILEMONEY-SIGNATURE",
                "X-MobileMoney-Signature",
                "X-Signature",
                "X-Hub-Signature",
                "X-Verify-Signature",
            ],
        )

        if not webhook_secret or not signature_header:
            return Response(
                {"detail": "Webhook Mobile Money non configuré."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        ok = _verify_signature(webhook_secret, request.body, signature_header)
        if not ok:
            return Response({"detail": "Signature Mobile Money invalide."}, status=status.HTTP_400_BAD_REQUEST)

        payload = request.data or {}
        external_id = str(payload.get("id") or "mobile-money-webhook")
        user_id = (payload.get("metadata") or {}).get("user_id")
        metadata = payload.get("metadata") or {}
        raw_amount = payload.get("amount") or payload.get("amount_total") or 0
        currency = (payload.get("currency") or "USD").upper()
        plan = metadata.get("plan") or "premium"

        amount_decimal = Decimal(raw_amount) / Decimal(100) if raw_amount else Decimal("0.00")

        if not user_id:
            return Response(
                {"detail": "user_id manquant dans metadata (exemple)."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = get_object_or_404(User, pk=user_id)

        tx, _ = Transaction.objects.get_or_create(
            provider=Transaction.Provider.MOBILE_MONEY,
            external_id=external_id,
            defaults={
                "user": user,
                "amount": amount_decimal,
                "currency": currency,
                "plan": plan,
                "provider_payload": payload,
            },
        )
        tx.user = user
        tx.amount = amount_decimal
        tx.currency = currency
        tx.plan = plan
        tx.provider_payload = payload
        tx.status = Transaction.Status.SUCCESS
        tx.save(update_fields=["user", "amount", "currency", "plan", "provider_payload", "status"])

        if user.role != "premium":
            user.role = "premium"
            user.save(update_fields=["role"])

        notification = PaymentNotification.objects.create(
            user=user,
            transaction=tx,
            type=PaymentNotification.Type.SUCCESS,
            message="Mobile Money: paiement confirmé (webhook).",
        )

        AuditLog.objects.create(
            event_type="payment.success",
            actor=None,
            target_user=user,
            action="mobile_money_webhook",
            metadata={"external_id": external_id},
        )

        return Response(
            {"detail": "Webhook Mobile Money traité.", "notification": PaymentNotificationSerializer(notification).data},
            status=status.HTTP_200_OK,
        )
