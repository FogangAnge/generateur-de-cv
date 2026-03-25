from django.conf import settings
from django.db import models


class AuditLog(models.Model):
    """
    Traçabilité (audit) des actions critiques.

    On enregistre par exemple :
    - verrouillage / déverrouillage de compte
    - création/modification/suppression CV/portfolio
    - validation paiement (premium)
    """

    created_at = models.DateTimeField(auto_now_add=True)

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="audit_logs_actor",
    )
    target_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="audit_logs_target_user",
    )

    event_type = models.CharField(max_length=100)
    action = models.CharField(max_length=100, blank=True, default="")

    # Target générique (optionnel)
    target_model = models.CharField(max_length=120, blank=True, default="")
    target_id = models.CharField(max_length=120, blank=True, default="")

    path = models.CharField(max_length=255, blank=True, default="")
    ip_address = models.CharField(max_length=64, blank=True, default="")

    metadata = models.JSONField(null=True, blank=True, default=dict)

    class Meta:
        indexes = [
            models.Index(fields=["event_type", "created_at"]),
            models.Index(fields=["target_user", "created_at"]),
        ]

    def __str__(self):
        return f"AuditLog({self.event_type})"


class UnlockRequest(models.Model):
    """Demande de déverrouillage compte, validée par un admin."""

    class Status(models.TextChoices):
        PENDING = "pending", "En attente"
        APPROVED = "approved", "Approuvé"
        REJECTED = "rejected", "Rejeté"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="unlock_requests",
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)

    reason = models.TextField(blank=True, default="")
    requested_at = models.DateTimeField(auto_now_add=True)

    decided_at = models.DateTimeField(null=True, blank=True)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="unlock_requests_decided",
    )
    decision_note = models.TextField(blank=True, default="")

    class Meta:
        indexes = [
            models.Index(fields=["status", "requested_at"]),
        ]

    def __str__(self):
        return f"UnlockRequest(user={self.user_id}, status={self.status})"


class Template(models.Model):
    """
    Templates gratuits et premium (CV et portfolio).

    On stocke une config JSON pour rendre dynamiquement côté backend.
    """

    class Tier(models.TextChoices):
        FREE = "free", "Gratuit"
        PREMIUM = "premium", "Premium"

    class Category(models.TextChoices):
        CV = "cv", "CV"
        PORTFOLIO = "portfolio", "Portfolio"

    name = models.CharField(max_length=150)
    category = models.CharField(max_length=20, choices=Category.choices)
    tier = models.CharField(max_length=10, choices=Tier.choices, default=Tier.FREE)

    is_active = models.BooleanField(default=True)
    # Config abstraite permettant au renderer de construire le rendu.
    config = models.JSONField(null=True, blank=True, default=dict)
    # Assets uploadés par admin/super-admin
    preview_image = models.ImageField(upload_to="templates/previews/", null=True, blank=True)
    template_file = models.FileField(upload_to="templates/files/", null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [("name", "category")]

    def __str__(self):
        return f"Template({self.category}:{self.name}:{self.tier})"
