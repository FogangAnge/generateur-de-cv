from django.apps import AppConfig


class AdminConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'admin'
    # Évite la collision avec `django.contrib.admin` (label Django: "admin").
    label = "pro_admin"
