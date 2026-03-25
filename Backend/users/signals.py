from django.db.models.signals import post_save
from django.dispatch import receiver

from users.models import User
from users.services.rbac import sync_legacy_role_membership


@receiver(post_save, sender=User)
def sync_user_role_membership(sender, instance: User, **kwargs):
    """
    Maintient la cohérence entre le champ legacy `user.role`
    et la relation M2M `user.roles`.
    """
    try:
        sync_legacy_role_membership(instance)
    except Exception:
        # Ne jamais casser le save utilisateur sur un échec de sync RBAC.
        pass

