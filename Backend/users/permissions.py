from rest_framework.permissions import BasePermission, SAFE_METHODS
from users.services.rbac import has_permission as rbac_has_permission


class IsSelfOrReadOnly(BasePermission):
    """
    Autorise l'accès si l'objet appartient à l'utilisateur courant.

    Utilisation: pour les endpoints liés à `request.user` (CV, portfolio, etc.).
    """

    def has_object_permission(self, request, view, obj):
        # Lecture autorisée (GET/HEAD/OPTIONS) pour tout utilisateur authentifié
        # selon les règles viewset (ou permission globale).
        if request.method in SAFE_METHODS:
            return True
        return getattr(obj, "user_id", None) == request.user.id


class HasRole(BasePermission):
    """Vérifie qu'un user a un rôle dans la liste."""

    required_roles: set[str] = set()

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        current = set()
        legacy = getattr(request.user, "role", None)
        if legacy:
            current.add(str(legacy))
        try:
            current.update(request.user.roles.values_list("name", flat=True))
        except Exception:
            pass
        return bool(current.intersection(self.required_roles))


class IsAdminOrSuperAdmin(HasRole):
    required_roles = {"admin", "super_admin"}


class IsSuperAdmin(HasRole):
    required_roles = {"super_admin"}


class IsPremiumOrAdmin(HasRole):
    required_roles = {"premium", "admin", "super_admin"}


class RBACPermissionRequired(BasePermission):
    """
    Permission DRF dynamique basée sur un code permission.

    Utilisation:
    - vue APIView: définir `required_permission_code = "admin.dashboard.view"`
    - viewset: définir `permission_required_map = {"create": "cv.create", ...}`
    """

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        code = getattr(view, "required_permission_code", None)
        mapping = getattr(view, "permission_required_map", None)
        action = getattr(view, "action", None)
        if not code and mapping and action:
            code = mapping.get(action)

        # Si aucun code n'est défini, on laisse passer (autres permissions gèrent).
        if not code:
            return True
        return rbac_has_permission(request.user, code)

