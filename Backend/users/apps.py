from django.apps import AppConfig


class UsersConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'users'

    def ready(self):
        # Enregistre les signaux (sync rôle legacy <-> RBAC M2M).
        import users.signals  # noqa: F401
