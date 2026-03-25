from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.db import migrations


def seed_ca_christine_template(apps, schema_editor):
    Template = apps.get_model("pro_admin", "Template")

    media_root = Path(str(settings.MEDIA_ROOT))
    preview_path = media_root / "templates" / "previews" / "CV_CA_Christine_preview.png"
    template_file_path = media_root / "templates" / "files" / "CV_ANABA_Christine_AssistanteDirection.docx"

    defaults = {
        "tier": "free",
        "config": {"style": "ca-christine", "accent_color": "#2d66d8"},
        "is_active": True,
    }

    preview_fh = None
    template_fh = None

    try:
        if preview_path.exists():
            preview_fh = open(preview_path, "rb")
            defaults["preview_image"] = File(preview_fh, name=preview_path.name)

        if template_file_path.exists():
            template_fh = open(template_file_path, "rb")
            defaults["template_file"] = File(template_fh, name=template_file_path.name)

        Template.objects.update_or_create(
            name="CA Christine",
            category="cv",
            defaults=defaults,
        )
    finally:
        if preview_fh:
            preview_fh.close()
        if template_fh:
            template_fh.close()


class Migration(migrations.Migration):
    dependencies = [
        ("pro_admin", "0004_template_preview_image_template_template_file"),
    ]

    operations = [
        migrations.RunPython(seed_ca_christine_template, reverse_code=migrations.RunPython.noop),
    ]

