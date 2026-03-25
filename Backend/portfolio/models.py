from django.conf import settings
from django.db import models


class Portfolio(models.Model):
    """Portfolio principal (multi-portfolio possible)."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="portfolios"
    )
    title = models.CharField(max_length=200)
    headline = models.CharField(max_length=200, blank=True, default="")
    about = models.TextField(blank=True, default="")
    website = models.URLField(blank=True, default="")

    template = models.ForeignKey(
        "pro_admin.Template",
        on_delete=models.PROTECT,
        related_name="portfolio_templates",
        help_text="Template utilisé pour rendre le portfolio (catégorie portfolio).",
    )
    is_default = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [models.Index(fields=["user", "updated_at"])]

    def __str__(self):
        return f"Portfolio(id={self.id}, user={self.user_id}, title={self.title})"


class PortfolioProject(models.Model):
    """Projet dans le portfolio."""

    portfolio = models.ForeignKey(
        Portfolio, on_delete=models.CASCADE, related_name="projects"
    )
    order = models.PositiveIntegerField(default=0)

    name = models.CharField(max_length=200)
    description = models.TextField(blank=True, default="")
    link = models.URLField(blank=True, default="")

    class Meta:
        ordering = ["order", "id"]


class PortfolioSkill(models.Model):
    """Compétence dans le portfolio."""

    portfolio = models.ForeignKey(
        Portfolio, on_delete=models.CASCADE, related_name="skills"
    )
    order = models.PositiveIntegerField(default=0)

    name = models.CharField(max_length=200)
    level = models.CharField(max_length=100, blank=True, default="")

    class Meta:
        ordering = ["order", "id"]


class PortfolioLink(models.Model):
    """Lien externe (GitHub, LinkedIn, site web, etc.)."""

    portfolio = models.ForeignKey(
        Portfolio, on_delete=models.CASCADE, related_name="links"
    )
    order = models.PositiveIntegerField(default=0)

    label = models.CharField(max_length=120)
    url = models.URLField()

    class Meta:
        ordering = ["order", "id"]
