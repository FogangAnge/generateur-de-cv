from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404
from django.utils import timezone

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.generics import ListAPIView
from rest_framework.permissions import IsAuthenticated, AllowAny

from .models import AuditLog, Template, UnlockRequest
from users.permissions import RBACPermissionRequired
from users.models import Permission, Role, RolePermission
from users.serializers import PermissionSerializer, RoleSerializer
from .serializers import (
    AuditLogSerializer,
    CVListSerializer,
    LockUnlockSerializer,
    PortfolioListSerializer,
    TemplateSerializer,
    TransactionListSerializer,
    UnlockDecisionSerializer,
    UnlockRequestSerializer,
    UserListSerializer,
    UserRoleUpdateSerializer,
)

from cv.models import CV
from portfolio.models import Portfolio
from payments.models import Transaction


class DashboardView(APIView):
    """GET: statistiques dashboard pour admin."""

    permission_classes = [IsAuthenticated, RBACPermissionRequired]
    required_permission_code = "admin.dashboard.view"

    @extend_schema(
        description="Statistiques pour tableau de bord admin (utilisateurs, CV/portfolio, paiements, demandes de déverrouillage)."
    )
    def get(self, request):
        User = get_user_model()

        # Imports locaux (évite les erreurs si certains modèles n'existent pas encore au moment du démarrage).
        from cv.models import CV
        from portfolio.models import Portfolio
        from payments.models import Transaction
        from django.db.models import Count, Sum
        from datetime import timedelta

        pending_unlocks = UnlockRequest.objects.filter(status=UnlockRequest.Status.PENDING).count()
        premium_users = User.objects.filter(role="premium").count()

        # --- MRR / Revenus ---
        now = timezone.now()
        revenue_window_start = now - timedelta(days=30)
        premium_revenue_qs = Transaction.objects.filter(
            status=Transaction.Status.SUCCESS,
            created_at__gte=revenue_window_start,
            plan="premium",
        )
        mrr_decimal = premium_revenue_qs.aggregate(total=Sum("amount")).get("total") or 0
        # convert Decimal -> float for frontend charts
        try:
            mrr = float(mrr_decimal)
        except Exception:
            mrr = 0

        revenue_by_plan_qs = (
            Transaction.objects.filter(
                status=Transaction.Status.SUCCESS,
                created_at__gte=revenue_window_start,
            )
            .values("plan")
            .annotate(amount=Sum("amount"))
            .order_by("-amount")
        )
        revenue_by_plan = [
            {"plan": item.get("plan", "unknown"), "amount": float(item.get("amount") or 0)}
            for item in revenue_by_plan_qs
        ]

        # --- CVs par jour (7 derniers jours) ---
        days_back = 6
        start_day = (now.date() - timedelta(days=days_back))
        date_list = [start_day + timedelta(days=i) for i in range(days_back + 1)]
        cvs_counts_qs = (
            CV.objects.filter(created_at__date__gte=start_day)
            .values("created_at__date")
            .annotate(count=Count("id"))
        )
        counts_map = {row["created_at__date"]: row["count"] for row in cvs_counts_qs}
        cvs_per_day = [
            {"date": d.strftime("%Y-%m-%d"), "count": int(counts_map.get(d, 0))}
            for d in date_list
        ]

        return Response(
            {
                "users_count": User.objects.count(),
                "premium_users_count": premium_users,
                "cvs_count": CV.objects.count(),
                "portfolios_count": Portfolio.objects.count(),
                "transactions_count": Transaction.objects.count(),
                "pending_unlock_requests": pending_unlocks,
                "mrr": mrr,
                "charts": {
                    "cvs_per_day": cvs_per_day,
                    "revenue_by_plan": revenue_by_plan,
                },
            }
        )


class AuditLogListView(ListAPIView):
    """GET: liste logs d'audit (pagination via DRF)."""

    permission_classes = [IsAuthenticated, RBACPermissionRequired]
    required_permission_code = "admin.audit.read"
    serializer_class = AuditLogSerializer

    def get_queryset(self):
        qs = AuditLog.objects.all().order_by("-created_at")
        event_type = self.request.query_params.get("event_type")
        target_user_id = self.request.query_params.get("target_user_id")
        if event_type:
            qs = qs.filter(event_type=event_type)
        if target_user_id:
            qs = qs.filter(target_user_id=target_user_id)
        return qs


class UnlockRequestListView(ListAPIView):
    """GET: liste demandes de déverrouillage compte."""

    permission_classes = [IsAuthenticated, RBACPermissionRequired]
    required_permission_code = "admin.unlock.manage"
    serializer_class = UnlockRequestSerializer

    def get_queryset(self):
        qs = UnlockRequest.objects.select_related("user", "decided_by").order_by("-requested_at")
        status_q = self.request.query_params.get("status")
        if status_q:
            qs = qs.filter(status=status_q)
        return qs


class UnlockDecisionView(APIView):
    """POST: approuve ou rejette une demande de déverrouillage."""

    permission_classes = [IsAuthenticated, RBACPermissionRequired]
    required_permission_code = "admin.unlock.manage"

    def post(self, request, pk: int, decision: str):
        unlock_req = get_object_or_404(UnlockRequest, pk=pk)
        if unlock_req.status != UnlockRequest.Status.PENDING:
            return Response(
                {"detail": "La demande n'est plus en attente."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = UnlockDecisionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        target_user = unlock_req.user

        decision_note = serializer.validated_data.get("decision_note", "").strip()
        now = timezone.now()

        if decision == "approve":
            target_user.unlock()
            unlock_req.status = UnlockRequest.Status.APPROVED
            unlock_req.decided_at = now
            unlock_req.decided_by = request.user
            unlock_req.decision_note = decision_note
            unlock_req.save(update_fields=["status", "decided_at", "decided_by", "decision_note"])

            AuditLog.objects.create(
                event_type="account.unlocked",
                actor=request.user,
                target_user=target_user,
                action="unlock",
                metadata={"unlock_request_id": unlock_req.id, "decision_note": decision_note},
            )
            return Response({"detail": "Compte déverrouillé."})

        if decision == "reject":
            unlock_req.status = UnlockRequest.Status.REJECTED
            unlock_req.decided_at = now
            unlock_req.decided_by = request.user
            unlock_req.decision_note = decision_note
            unlock_req.save(update_fields=["status", "decided_at", "decided_by", "decision_note"])

            AuditLog.objects.create(
                event_type="account.unlock_rejected",
                actor=request.user,
                target_user=target_user,
                action="unlock_reject",
                metadata={"unlock_request_id": unlock_req.id, "decision_note": decision_note},
            )
            return Response({"detail": "Demande rejetée."})

        return Response({"detail": "Décision invalide."}, status=status.HTTP_400_BAD_REQUEST)


class TemplateListCreateView(APIView):
    """GET: list templates; POST: créer template (admin/super-admin via RBAC)."""

    permission_classes = [IsAuthenticated, RBACPermissionRequired]

    def get_permissions(self):
        # lecture templates admin
        self.required_permission_code = "admin.templates.read"
        if self.request.method == "POST":
            self.required_permission_code = "admin.templates.manage"
        return [perm() for perm in self.permission_classes]

    def get(self, request):
        qs = Template.objects.filter(is_active=True)
        serializer = TemplateSerializer(qs, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = TemplateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        tmpl = serializer.save()
        return Response(TemplateSerializer(tmpl).data, status=status.HTTP_201_CREATED)


class TemplateRetrieveUpdateView(APIView):
    """GET/PATCH template (admin/super-admin via RBAC)."""

    permission_classes = [IsAuthenticated, RBACPermissionRequired]

    def get_permissions(self):
        self.required_permission_code = "admin.templates.read"
        if self.request.method in {"PATCH", "PUT"}:
            self.required_permission_code = "admin.templates.manage"
        return [perm() for perm in self.permission_classes]

    def get(self, request, pk: int):
        tmpl = get_object_or_404(Template, pk=pk, is_active=True)
        return Response(TemplateSerializer(tmpl).data)

    def patch(self, request, pk: int):
        tmpl = get_object_or_404(Template, pk=pk)
        serializer = TemplateSerializer(instance=tmpl, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class UsersListView(ListAPIView):
    """GET: liste des utilisateurs (admin/super-admin)."""

    permission_classes = [IsAuthenticated, RBACPermissionRequired]
    required_permission_code = "admin.users.read"
    serializer_class = UserListSerializer

    def get_queryset(self):
        return get_user_model().objects.all().order_by("-id")


class UserRoleUpdateView(APIView):
    """PATCH: mettre à jour le rôle d'un utilisateur (super-admin uniquement)."""

    permission_classes = [IsAuthenticated, RBACPermissionRequired]
    required_permission_code = "admin.users.manage_roles"

    def patch(self, request, pk: int):
        serializer = UserRoleUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        target_user = get_object_or_404(get_user_model(), pk=pk)

        new_role = serializer.validated_data["role"]
        target_user.role = new_role
        target_user.save(update_fields=["role"])

        AuditLog.objects.create(
            event_type="admin.user.role_updated",
            actor=request.user,
            target_user=target_user,
            action="role_update",
            metadata={"role": new_role},
            ip_address=str(request.META.get("REMOTE_ADDR", ""))[:64],
            path=getattr(request, "path", ""),
        )

        return Response(UserListSerializer(target_user).data)


class UserLockView(APIView):
    """POST: verrouiller/déverrouiller un utilisateur (admin/super-admin)."""

    permission_classes = [IsAuthenticated, RBACPermissionRequired]
    required_permission_code = "admin.users.lock_unlock"

    def post(self, request, pk: int, action: str):
        target_user = get_object_or_404(get_user_model(), pk=pk)
        serializer = LockUnlockSerializer(data=request.data or {})
        serializer.is_valid(raise_exception=True)

        reason = serializer.validated_data.get("reason") or "Verrouillage via admin"

        if action == "lock":
            if not target_user.is_locked:
                target_user.lock(reason=reason)
            AuditLog.objects.create(
                event_type="account.locked_by_admin",
                actor=request.user,
                target_user=target_user,
                action="lock",
                metadata={"reason": reason},
            )
            return Response({"detail": "Compte verrouillé."})

        if action == "unlock":
            if target_user.is_locked:
                target_user.unlock()
            AuditLog.objects.create(
                event_type="account.unlocked_by_admin",
                actor=request.user,
                target_user=target_user,
                action="unlock",
                metadata={"reason": reason},
            )
            return Response({"detail": "Compte déverrouillé."})

        return Response({"detail": "Action invalide."}, status=status.HTTP_400_BAD_REQUEST)


class CVListView(ListAPIView):
    """GET: liste CV (admin/super-admin)."""

    permission_classes = [IsAuthenticated, RBACPermissionRequired]
    required_permission_code = "admin.dashboard.view"
    serializer_class = CVListSerializer

    def get_queryset(self):
        return CV.objects.all().select_related("user", "template").order_by("-updated_at")  # type: ignore[name-defined]


class PortfolioListView(ListAPIView):
    """GET: liste portfolios (admin/super-admin)."""

    permission_classes = [IsAuthenticated, RBACPermissionRequired]
    required_permission_code = "admin.dashboard.view"
    serializer_class = PortfolioListSerializer

    def get_queryset(self):
        return Portfolio.objects.all().select_related("user", "template").order_by("-updated_at")  # type: ignore[name-defined]


class TransactionListView(ListAPIView):
    """GET: liste transactions (admin/super-admin)."""

    permission_classes = [IsAuthenticated, RBACPermissionRequired]
    required_permission_code = "admin.dashboard.view"
    serializer_class = TransactionListSerializer

    def get_queryset(self):
        return Transaction.objects.all().select_related("user").order_by("-created_at")


class RBACMatrixView(APIView):
    """GET: rôles + permissions + matrice rôle-permissions."""

    permission_classes = [IsAuthenticated, RBACPermissionRequired]
    required_permission_code = "admin.users.read"

    def get(self, request):
        roles = Role.objects.all().order_by("id")
        permissions = Permission.objects.all().order_by("code")
        links = RolePermission.objects.all().values("role_id", "permission_id")

        matrix = {}
        for role in roles:
            matrix[str(role.id)] = []
        for link in links:
            matrix[str(link["role_id"])].append(link["permission_id"])

        return Response(
            {
                "roles": RoleSerializer(roles, many=True).data,
                "permissions": PermissionSerializer(permissions, many=True).data,
                "matrix": matrix,
            }
        )


class RBACRolePermissionsUpdateView(APIView):
    """PUT: remplace les permissions d'un rôle (super-admin)."""

    permission_classes = [IsAuthenticated, RBACPermissionRequired]
    required_permission_code = "admin.users.manage_roles"

    def put(self, request, role_id: int):
        role = get_object_or_404(Role, pk=role_id)
        permission_ids = request.data.get("permission_ids", [])
        if not isinstance(permission_ids, list):
            return Response({"detail": "permission_ids doit être une liste."}, status=status.HTTP_400_BAD_REQUEST)

        valid_ids = set(Permission.objects.filter(id__in=permission_ids).values_list("id", flat=True))
        # Remplacement total de la matrice pour le rôle
        RolePermission.objects.filter(role=role).exclude(permission_id__in=valid_ids).delete()
        existing = set(RolePermission.objects.filter(role=role).values_list("permission_id", flat=True))
        to_create = [pid for pid in valid_ids if pid not in existing]
        for pid in to_create:
            RolePermission.objects.create(role=role, permission_id=pid)

        AuditLog.objects.create(
            event_type="admin.rbac.role_permissions_updated",
            actor=request.user,
            action="rbac_update",
            target_model="role",
            target_id=str(role.id),
            metadata={"permission_ids": sorted(valid_ids)},
            path=getattr(request, "path", ""),
            ip_address=str(request.META.get("REMOTE_ADDR", ""))[:64],
        )

        return Response({"detail": "Permissions du rôle mises à jour.", "role_id": role.id})


class PublicTemplatePreviewListView(APIView):
    """GET public: exemples de templates actifs pour la landing page."""

    permission_classes = [AllowAny]

    def get(self, request):
        qs = Template.objects.filter(is_active=True).order_by("category", "name")
        data = []
        for t in qs:
            data.append(
                {
                    "id": t.id,
                    "name": t.name,
                    "category": t.category,
                    "tier": t.tier,
                    "preview_image": t.preview_image.url if t.preview_image else None,
                    "config": t.config or {},
                }
            )
        return Response(data)
