from functools import wraps

from django.http import JsonResponse

from users.services.rbac import has_permission


def permission_required(permission_code: str):
    """
    Décorateur Django classique pour sécuriser une vue par code permission RBAC.
    """

    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            user = getattr(request, "user", None)
            if not user or not user.is_authenticated:
                return JsonResponse({"detail": "Authentification requise."}, status=401)
            if not has_permission(user, permission_code):
                return JsonResponse(
                    {"detail": f"Permission refusée: {permission_code}"},
                    status=403,
                )
            return view_func(request, *args, **kwargs)

        return _wrapped

    return decorator

