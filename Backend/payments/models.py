from django.conf import settings
from django.db import models


class Transaction(models.Model):
    """Traque les paiements (Stripe/PayPal/Mobile Money)."""

    class Provider(models.TextChoices):
        STRIPE = "stripe", "Stripe"
        PAYPAL = "paypal", "PayPal"
        MOBILE_MONEY = "mobile_money", "Mobile Money"

    class Status(models.TextChoices):
        PENDING = "pending", "En attente"
        SUCCESS = "success", "Succès"
        FAILED = "failed", "Échec"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="transactions"
    )
    provider = models.CharField(max_length=30, choices=Provider.choices)
    external_id = models.CharField(max_length=200)

    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=10, default="USD")

    plan = models.CharField(max_length=50, default="premium")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)

    provider_payload = models.JSONField(null=True, blank=True, default=dict)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [("provider", "external_id")]
        indexes = [models.Index(fields=["user", "status", "created_at"])]

    def __str__(self):
        return f"Transaction(provider={self.provider}, external_id={self.external_id}, status={self.status})"


class PaymentNotification(models.Model):
    """Notification envoyée (via API poll) au frontend sur succès/échec."""

    class Status(models.TextChoices):
        UNREAD = "unread", "Non lue"
        READ = "read", "Lu"

    class Type(models.TextChoices):
        SUCCESS = "success", "Succès"
        FAILED = "failed", "Echec"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="payment_notifications"
    )
    transaction = models.ForeignKey(
        Transaction, on_delete=models.CASCADE, related_name="notifications"
    )

    status = models.CharField(max_length=10, choices=Status.choices, default=Status.UNREAD)
    type = models.CharField(max_length=10, choices=Type.choices)
    message = models.CharField(max_length=500, blank=True, default="")

    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=["user", "status", "created_at"])]

    def mark_read(self):
        from django.utils import timezone

        self.status = PaymentNotification.Status.READ
        self.read_at = timezone.now()
        self.save(update_fields=["status", "read_at"])

    def __str__(self):
        return f"PaymentNotification(user={self.user_id}, type={self.type}, status={self.status})"
