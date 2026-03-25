from django.urls import path

from .views import (
    AuditLogListView,
    DashboardView,
    CVListView,
    RBACMatrixView,
    RBACRolePermissionsUpdateView,
    PublicTemplatePreviewListView,
    TemplateListCreateView,
    TemplateRetrieveUpdateView,
    UnlockDecisionView,
    UnlockRequestListView,
    PortfolioListView,
    TransactionListView,
    UserLockView,
    UserRoleUpdateView,
    UsersListView,
)

urlpatterns = [
    path("dashboard/", DashboardView.as_view(), name="admin-dashboard"),
    path("audit-logs/", AuditLogListView.as_view(), name="admin-audit-logs"),
    path("unlock-requests/", UnlockRequestListView.as_view(), name="admin-unlock-requests"),
    path(
        "unlock-requests/<int:pk>/approve/",
        UnlockDecisionView.as_view(),
        {"decision": "approve"},
        name="unlock-approve",
    ),
    path(
        "unlock-requests/<int:pk>/reject/",
        UnlockDecisionView.as_view(),
        {"decision": "reject"},
        name="unlock-reject",
    ),
    path("templates/", TemplateListCreateView.as_view(), name="templates"),
    path("templates/<int:pk>/", TemplateRetrieveUpdateView.as_view(), name="template-detail"),
    path("users/", UsersListView.as_view(), name="admin-users"),
    path("users/<int:pk>/role/", UserRoleUpdateView.as_view(), name="admin-user-role"),
    path("users/<int:pk>/lock/", UserLockView.as_view(), {"action": "lock"}, name="admin-user-lock"),
    path("users/<int:pk>/unlock/", UserLockView.as_view(), {"action": "unlock"}, name="admin-user-unlock"),
    path("cvs/", CVListView.as_view(), name="admin-cvs"),
    path("portfolios/", PortfolioListView.as_view(), name="admin-portfolios"),
    path("transactions/", TransactionListView.as_view(), name="admin-transactions"),
    path("rbac/", RBACMatrixView.as_view(), name="admin-rbac-matrix"),
    path("rbac/roles/<int:role_id>/permissions/", RBACRolePermissionsUpdateView.as_view(), name="admin-rbac-role-permissions"),
    path("templates/public/", PublicTemplatePreviewListView.as_view(), name="public-template-previews"),
]
