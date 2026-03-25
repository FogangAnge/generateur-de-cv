from django.conf import settings
from django.db import models


class CV(models.Model):
    """Modèle CV principal (multi-CV par utilisateur)."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="cvs"
    )
    title = models.CharField(max_length=200)
    summary = models.TextField(blank=True, default="")

    # Identité (utilisée par la prévisualisation live et l'export PDF)
    full_name = models.CharField(max_length=200, blank=True, default="")
    headline = models.CharField(max_length=200, blank=True, default="")

    # Photo du candidat (optionnelle)
    photo = models.ImageField(upload_to="cv_photos/", null=True, blank=True)

    # Ordre des sections côté frontend (ex: ["experience","skills","education","projects"])
    sections_order = models.JSONField(null=True, blank=True, default=list)

    template = models.ForeignKey(
        "pro_admin.Template",
        on_delete=models.PROTECT,
        related_name="cv_templates",
        help_text="Template utilisé pour rendre le CV (catégorie CV).",
    )

    is_default = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [models.Index(fields=["user", "updated_at"])]

    def __str__(self):
        return f"CV(id={self.id}, user={self.user_id}, title={self.title})"


class Experience(models.Model):
    """Une entrée d'expérience dans un CV."""

    cv = models.ForeignKey(CV, on_delete=models.CASCADE, related_name="experiences")
    order = models.PositiveIntegerField(default=0)

    company = models.CharField(max_length=200)
    role = models.CharField(max_length=200)
    location = models.CharField(max_length=200, blank=True, default="")
    start_date = models.CharField(max_length=50, blank=True, default="")
    end_date = models.CharField(max_length=50, blank=True, default="")
    description = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["order", "id"]


class Skill(models.Model):
    """Une compétence dans un CV."""

    cv = models.ForeignKey(CV, on_delete=models.CASCADE, related_name="skills")
    order = models.PositiveIntegerField(default=0)

    name = models.CharField(max_length=200)
    level = models.CharField(max_length=100, blank=True, default="")

    class Meta:
        ordering = ["order", "id"]


class Education(models.Model):
    """Une entrée de formation dans un CV."""

    cv = models.ForeignKey(CV, on_delete=models.CASCADE, related_name="educations")
    order = models.PositiveIntegerField(default=0)

    school = models.CharField(max_length=200)
    degree = models.CharField(max_length=200, blank=True, default="")
    field_of_study = models.CharField(max_length=200, blank=True, default="")
    start_date = models.CharField(max_length=50, blank=True, default="")
    end_date = models.CharField(max_length=50, blank=True, default="")
    description = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["order", "id"]


class Project(models.Model):
    """Un projet dans un CV."""

    cv = models.ForeignKey(CV, on_delete=models.CASCADE, related_name="projects")
    order = models.PositiveIntegerField(default=0)

    name = models.CharField(max_length=200)
    description = models.TextField(blank=True, default="")
    link = models.URLField(blank=True, default="")

    class Meta:
        ordering = ["order", "id"]


class Tool(models.Model):
    """Outils informatiques utilisés (sidebar du template)."""

    cv = models.ForeignKey(CV, on_delete=models.CASCADE, related_name="tools")
    order = models.PositiveIntegerField(default=0)

    name = models.CharField(max_length=200)
    level = models.CharField(max_length=100, blank=True, default="")

    class Meta:
        ordering = ["order", "id"]


class Language(models.Model):
    """Langues parlées (sidebar du template)."""

    cv = models.ForeignKey(CV, on_delete=models.CASCADE, related_name="languages")
    order = models.PositiveIntegerField(default=0)

    name = models.CharField(max_length=120)
    level = models.CharField(max_length=100, blank=True, default="")

    class Meta:
        ordering = ["order", "id"]


class Interest(models.Model):
    """Centres d'intérêt (sidebar du template)."""

    cv = models.ForeignKey(CV, on_delete=models.CASCADE, related_name="interests")
    order = models.PositiveIntegerField(default=0)

    name = models.CharField(max_length=200)

    class Meta:
        ordering = ["order", "id"]
