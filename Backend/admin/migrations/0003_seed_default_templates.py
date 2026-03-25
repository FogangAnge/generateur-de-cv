from django.db import migrations


def seed_templates(apps, schema_editor):
    Template = apps.get_model("pro_admin", "Template")

    templates = [
        {
            "name": "Minimal Free",
            "category": "cv",
            "tier": "free",
            "config": {"style": "minimal", "accent_color": "#2563eb"},
            "is_active": True,
        },
        {
            "name": "Modern Premium",
            "category": "cv",
            "tier": "premium",
            "config": {"style": "modern", "accent_color": "#7c3aed"},
            "is_active": True,
        },
        {
            "name": "Portfolio Free",
            "category": "portfolio",
            "tier": "free",
            "config": {"style": "simple", "accent_color": "#10b981"},
            "is_active": True,
        },
        {
            "name": "Portfolio Premium",
            "category": "portfolio",
            "tier": "premium",
            "config": {"style": "gallery", "accent_color": "#f97316"},
            "is_active": True,
        },
    ]

    for t in templates:
        Template.objects.update_or_create(
            name=t["name"],
            category=t["category"],
            defaults={
                "tier": t["tier"],
                "config": t["config"],
                "is_active": t["is_active"],
            },
        )


class Migration(migrations.Migration):
    dependencies = [
        ("pro_admin", "0002_initial"),
    ]

    operations = [
        migrations.RunPython(seed_templates, reverse_code=migrations.RunPython.noop),
    ]

