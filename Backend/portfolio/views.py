import io

from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from drf_spectacular.utils import extend_schema
from rest_framework import permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet

from admin.models import Template
from users.permissions import IsSelfOrReadOnly, RBACPermissionRequired
from admin.models import AuditLog
from users.services.rbac import has_permission

from .models import Portfolio
from .serializers import PortfolioSerializer


class PortfolioTemplatesListView(APIView):
    """GET: liste templates portfolio accessibles (free/premium)."""

    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(description="Liste des templates portfolio disponibles et accès premium.")
    def get(self, request):
        qs = Template.objects.filter(category="portfolio", is_active=True)
        can_use_premium = has_permission(request.user, "template.use_premium")

        data = []
        for tmpl in qs:
            has_access = tmpl.tier == Template.Tier.FREE or can_use_premium
            data.append(
                {
                    "id": tmpl.id,
                    "name": tmpl.name,
                    "tier": tmpl.tier,
                    "has_access": has_access,
                    "config": tmpl.config,
                }
            )
        return Response(data)


class PortfolioViewSet(ModelViewSet):
    """CRUD portfolio + preview/export PDF + export JSON."""

    serializer_class = PortfolioSerializer
    permission_classes = [permissions.IsAuthenticated, IsSelfOrReadOnly, RBACPermissionRequired]
    permission_required_map = {
        "list": "portfolio.read_own",
        "retrieve": "portfolio.read_own",
        "create": "portfolio.create",
        "partial_update": "portfolio.update_own",
        "update": "portfolio.update_own",
        "destroy": "portfolio.delete_own",
        "preview": "portfolio.read_own",
        "export_pdf": "portfolio.export",
        "export_json": "portfolio.export",
    }
    queryset = Portfolio.objects.all().order_by("-updated_at")

    def get_queryset(self):
        return (
            Portfolio.objects.filter(user=self.request.user)
            .order_by("-updated_at")
            .prefetch_related("projects", "skills", "links")
        )

    def perform_create(self, serializer):
        self.request._audit_skip_default = True
        portfolio = serializer.save()
        AuditLog.objects.create(
            event_type="portfolio.created",
            actor=self.request.user,
            target_user=portfolio.user,
            action="create",
            target_model="portfolio",
            target_id=str(portfolio.id),
            path=getattr(self.request, "path", ""),
            ip_address=str(self.request.META.get("REMOTE_ADDR", ""))[:64],
            metadata={"title": portfolio.title[:200], "template_id": getattr(portfolio.template, "id", None)},
        )

    def perform_update(self, serializer):
        self.request._audit_skip_default = True
        portfolio = serializer.save()
        AuditLog.objects.create(
            event_type="portfolio.updated",
            actor=self.request.user,
            target_user=portfolio.user,
            action="update",
            target_model="portfolio",
            target_id=str(portfolio.id),
            path=getattr(self.request, "path", ""),
            ip_address=str(self.request.META.get("REMOTE_ADDR", ""))[:64],
            metadata={"title": portfolio.title[:200], "template_id": getattr(portfolio.template, "id", None)},
        )

    def perform_destroy(self, instance):
        self.request._audit_skip_default = True
        portfolio_id = instance.id
        user = instance.user
        instance.delete()
        AuditLog.objects.create(
            event_type="portfolio.deleted",
            actor=self.request.user,
            target_user=user,
            action="delete",
            target_model="portfolio",
            target_id=str(portfolio_id),
            path=getattr(self.request, "path", ""),
            ip_address=str(self.request.META.get("REMOTE_ADDR", ""))[:64],
            metadata={"portfolio_id": portfolio_id},
        )

    @extend_schema(description="Apercu live du portfolio pour le frontend.")
    @action(detail=True, methods=["get"], url_path="preview")
    def preview(self, request, pk=None):
        portfolio = get_object_or_404(Portfolio, pk=pk, user=request.user)
        serializer = self.get_serializer(portfolio)
        return Response(serializer.data)

    @extend_schema(description="Export PDF du portfolio (backend-side).")
    @action(detail=True, methods=["post"], url_path="export/pdf")
    def export_pdf(self, request, pk=None):
        portfolio = get_object_or_404(Portfolio, pk=pk, user=request.user)
        request._audit_skip_default = True

        buffer = io.BytesIO()
        pdf = canvas.Canvas(buffer, pagesize=A4)
        width, height = A4

        y = height - 60
        pdf.setFont("Helvetica-Bold", 16)
        pdf.drawString(60, y, (portfolio.title or "")[:60])

        y -= 22
        pdf.setFont("Helvetica", 10)
        if portfolio.headline:
            pdf.drawString(60, y, portfolio.headline[:90])
            y -= 14
        if portfolio.website:
            pdf.drawString(60, y, portfolio.website[:90])
            y -= 14

        if portfolio.about:
            for line in portfolio.about.splitlines()[:6]:
                if y < 120:
                    pdf.showPage()
                    y = height - 60
                pdf.drawString(60, y, line[:100])
                y -= 14
            y -= 10

        pdf.setFont("Helvetica-Bold", 12)
        pdf.drawString(60, y, "Projets")
        y -= 18
        pdf.setFont("Helvetica", 10)
        for proj in portfolio.projects.all().order_by("order")[:15]:
            if y < 120:
                pdf.showPage()
                y = height - 60
                pdf.setFont("Helvetica", 10)
            pdf.drawString(60, y, proj.name[:60])
            y -= 14
            if proj.link:
                pdf.drawString(60, y, proj.link[:90])
                y -= 14
            if proj.description:
                for dl in proj.description.splitlines()[:1]:
                    pdf.drawString(70, y, dl[:100])
                    y -= 12
            y -= 6

        y -= 6
        pdf.setFont("Helvetica-Bold", 12)
        pdf.drawString(60, y, "Compétences")
        y -= 18
        pdf.setFont("Helvetica", 10)
        for sk in portfolio.skills.all().order_by("order")[:40]:
            if y < 120:
                pdf.showPage()
                y = height - 60
                pdf.setFont("Helvetica", 10)
            level = f" ({sk.level})" if sk.level else ""
            pdf.drawString(60, y, f"- {sk.name[:60]}{level}"[:100])
            y -= 14

        pdf.showPage()
        pdf.save()
        buffer.seek(0)

        resp = HttpResponse(buffer.read(), content_type="application/pdf")
        resp["Content-Disposition"] = f'attachment; filename="portfolio_{portfolio.id}.pdf"'
        AuditLog.objects.create(
            event_type="portfolio.export_pdf",
            actor=request.user,
            target_user=portfolio.user,
            action="export_pdf",
            target_model="portfolio",
            target_id=str(portfolio.id),
            path=getattr(request, "path", ""),
            ip_address=str(request.META.get("REMOTE_ADDR", ""))[:64],
            metadata={"title": portfolio.title[:200]},
        )
        return resp

    @extend_schema(description="Export JSON du portfolio (données pour le frontend).")
    @action(detail=True, methods=["get"], url_path="export/json")
    def export_json(self, request, pk=None):
        portfolio = get_object_or_404(Portfolio, pk=pk, user=request.user)
        request._audit_skip_default = True
        serializer = self.get_serializer(portfolio)
        AuditLog.objects.create(
            event_type="portfolio.export_json",
            actor=request.user,
            target_user=portfolio.user,
            action="export_json",
            target_model="portfolio",
            target_id=str(portfolio.id),
            path=getattr(request, "path", ""),
            ip_address=str(request.META.get("REMOTE_ADDR", ""))[:64],
            metadata={"title": portfolio.title[:200]},
        )
        return Response(serializer.data)

