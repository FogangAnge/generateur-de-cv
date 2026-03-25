from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.db import migrations


def seed_ca_christine_variant(apps, schema_editor):
    Template = apps.get_model("pro_admin", "Template")

    media_root = Path(str(settings.MEDIA_ROOT))
    preview_path = media_root / "templates" / "previews" / "CV_CA_Christine_preview_2.png"

    defaults = {
        "tier": "free",
        "config": {"style": "ca-christine-2", "accent_color": "#c8a04a"},
        "is_active": True,
    }

    preview_fh = None
    try:
        if preview_path.exists():
            preview_fh = open(preview_path, "rb")
            defaults["preview_image"] = File(preview_fh, name=preview_path.name)

        Template.objects.update_or_create(
            name="CA Christine (Gold)",
            category="cv",
            defaults=defaults,
        )
    finally:
        if preview_fh:
            preview_fh.close()


class Migration(migrations.Migration):
    dependencies = [
        ("pro_admin", "0005_seed_ca_christine_template_assets"),
    ]

    operations = [
        migrations.RunPython(seed_ca_christine_variant, reverse_code=migrations.RunPython.noop),
    ]

