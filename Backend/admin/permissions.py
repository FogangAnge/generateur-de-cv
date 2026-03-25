from users.permissions import IsAdminOrSuperAdmin, IsSuperAdmin


class IsAdminAPI(IsAdminOrSuperAdmin):
    """Accès admin (ADMIN ou SUPER_ADMIN)."""


class IsSuperAdminAPI(IsSuperAdmin):
    """Accès super-admin uniquement."""

