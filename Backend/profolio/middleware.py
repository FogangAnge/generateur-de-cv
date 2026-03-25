from __future__ import annotations

from typing import Any

from django.conf import settings
from django.utils.deprecation import MiddlewareMixin


class AuditMiddleware(MiddlewareMixin):
    """
    Middleware d'audit (actions critiques).

    Stratégie MVP:
    - Si l'utilisateur est authentifié
    - ET que la requête est sur une route `/api/...` listée dans `AUDIT_PATH_PREFIXES`
    - ET que la méthode est mutative (POST/PATCH/PUT/DELETE)
    - ET que l'endpoint n'est pas lié à l'auth (pour éviter d'exposer des secrets dans `metadata`)
    => crée un `admin.AuditLog` (lignes supplémentaires possibles via audit explicite dans les vues).
    """

    mutative_methods = {"POST", "PUT", "PATCH", "DELETE"}

    # endpoints d'auth à exclure (payload potentiellement sensible)
    excluded_auth_paths = {"/api/auth/login/", "/api/auth/register/"}

    def process_view(self, request, view_func, view_args, view_kwargs):
        request._audit_event_type = getattr(view_func, "audit_event_type", None)
        view_cls = getattr(view_func, "cls", None)
        if request._audit_event_type is None and view_cls:
            request._audit_event_type = getattr(view_cls, "audit_event_type", None)
        return None

    def process_response(self, request, response):
        # Si une vue crée explicitement ses propres logs d'audit détaillés,
        # elle peut demander au middleware de ne pas générer un log "générique".
        if getattr(request, "_audit_skip_default", False):
            return response

        # Conditions de base
        user = getattr(request, "user", None)
        if not user or not user.is_authenticated:
            return response

        if request.method not in self.mutative_methods:
            return response

        path = getattr(request, "path", "")

        if path in self.excluded_auth_paths or path.startswith("/api/auth/"):
            return response

        if not any(path.startswith(prefix) for prefix in getattr(settings, "AUDIT_PATH_PREFIXES", [])):
            return response

        # Logs uniquement si la réponse n'est pas un échec évident
        if getattr(response, "status_code", 500) >= 500:
            return response

        try:
            from admin.models import AuditLog
        except Exception:
            # Pas de modèle => pas d'audit (surtout pendant le bootstrap)
            return response

        url_name = None
        if hasattr(request, "resolver_match") and request.resolver_match:
            url_name = getattr(request.resolver_match, "url_name", None)

        event_type = getattr(request, "_audit_event_type", None) or "api.mutate"

        metadata: dict[str, Any] = {}
        if hasattr(request, "data"):
            # Ne pas sérialiser tout le payload (potentiellement volumineux/sensible).
            # On capture uniquement le champ "reason" ou "decision_note" si présent.
            for key in ("reason", "decision_note", "amount", "currency", "provider"):
                if key in request.data:
                    metadata[key] = request.data.get(key)

        AuditLog.objects.create(
            event_type=event_type,
            actor=user,
            target_user=None,
            action=url_name or "",
            target_model="request",
            target_id="",
            path=path,
            ip_address=str(request.META.get("REMOTE_ADDR", ""))[:64],
            metadata=metadata,
        )
        return response

