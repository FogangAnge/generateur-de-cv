from __future__ import annotations

from users.models import Permission, Role, UserRole


def _user_role_names(user) -> set[str]:
    names: set[str] = set()
    # Nouveau RBAC (M2M)
    try:
        names.update(user.roles.values_list("name", flat=True))
    except Exception:
        pass
    # Compatibilité legacy (champ user.role)
    legacy = getattr(user, "role", None)
    if legacy:
        names.add(str(legacy))
    return names


def has_permission(user, permission_code: str) -> bool:
    """
    Vérifie si un utilisateur possède une permission via ses rôles RBAC.

    - supporte le nouveau modèle Role/Permission/RolePermission
    - garde une compatibilité avec l'ancien champ `user.role`
    """
    if not user or not getattr(user, "is_authenticated", False):
        return False
    if getattr(user, "is_superuser", False):
        return True
    if not permission_code:
        return False

    role_names = _user_role_names(user)
    if not role_names:
        return False

    # Optimisation: un seul queryset SQL sur les permissions liées aux rôles.
    return Permission.objects.filter(
        code=permission_code,
        permission_roles__role__name__in=role_names,
    ).exists()


def sync_legacy_role_membership(user) -> None:
    """
    Synchronise le champ legacy `user.role` vers la table M2M `user.roles`.
    """
    legacy = getattr(user, "role", None)
    if not legacy:
        return
    role_obj, _ = Role.objects.get_or_create(name=legacy, defaults={"description": legacy})
    if not user.roles.filter(pk=role_obj.pk).exists():
        user.roles.add(role_obj)


DEFAULT_PERMISSION_MATRIX: dict[str, list[str]] = {
    UserRole.USER: [
        "cv.read_own",
        "cv.create",
        "cv.update_own",
        "cv.delete_own",
        "cv.export",
        "portfolio.read_own",
        "portfolio.create",
        "portfolio.update_own",
        "portfolio.delete_own",
        "portfolio.export",
    ],
    UserRole.PREMIUM: [
        "cv.read_own",
        "cv.create",
        "cv.update_own",
        "cv.delete_own",
        "cv.export",
        "portfolio.read_own",
        "portfolio.create",
        "portfolio.update_own",
        "portfolio.delete_own",
        "portfolio.export",
        "template.use_premium",
    ],
    UserRole.ADMIN: [
        "cv.read_own",
        "cv.create",
        "cv.update_own",
        "cv.delete_own",
        "cv.export",
        "portfolio.read_own",
        "portfolio.create",
        "portfolio.update_own",
        "portfolio.delete_own",
        "portfolio.export",
        "template.use_premium",
        "admin.dashboard.view",
        "admin.audit.read",
        "admin.templates.read",
        "admin.templates.manage",
    ],
    UserRole.SUPER_ADMIN: [
        "cv.read_own",
        "cv.create",
        "cv.update_own",
        "cv.delete_own",
        "cv.export",
        "portfolio.read_own",
        "portfolio.create",
        "portfolio.update_own",
        "portfolio.delete_own",
        "portfolio.export",
        "template.use_premium",
        "admin.dashboard.view",
        "admin.audit.read",
        "admin.templates.read",
        "admin.templates.manage",
        "admin.users.read",
        "admin.users.manage_roles",
        "admin.users.lock_unlock",
        "admin.unlock.manage",
    ],
}

