import io

from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from drf_spectacular.utils import extend_schema
from rest_framework import permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet

from admin.models import Template
from users.permissions import IsSelfOrReadOnly, RBACPermissionRequired
from admin.models import AuditLog
from users.services.rbac import has_permission

from .models import CV
from .serializers import CVSerializer


class CVTemplatesListView(APIView):
    """GET: liste templates CV accessibles (free/premium)."""

    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(description="Liste des templates CV disponibles et accès premium.")
    def get(self, request):
        qs = Template.objects.filter(category="cv", is_active=True)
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


class CVViewSet(ModelViewSet):
    """CRUD CV (sections incluses) + preview/export."""

    serializer_class = CVSerializer
    permission_classes = [permissions.IsAuthenticated, IsSelfOrReadOnly, RBACPermissionRequired]
    permission_required_map = {
        "list": "cv.read_own",
        "retrieve": "cv.read_own",
        "create": "cv.create",
        "partial_update": "cv.update_own",
        "update": "cv.update_own",
        "destroy": "cv.delete_own",
        "preview": "cv.read_own",
        "export_pdf": "cv.export",
        "upload_photo": "cv.update_own",
    }
    queryset = CV.objects.all().order_by("-updated_at")

    def get_queryset(self):
        return (
            CV.objects.filter(user=self.request.user)
            .order_by("-updated_at")
            .prefetch_related("experiences", "skills", "educations", "projects", "tools", "languages", "interests")
        )

    def perform_create(self, serializer):
        self.request._audit_skip_default = True
        cv = serializer.save()
        AuditLog.objects.create(
            event_type="cv.created",
            actor=self.request.user,
            target_user=cv.user,
            action="create",
            target_model="cv",
            target_id=str(cv.id),
            path=getattr(self.request, "path", ""),
            ip_address=str(self.request.META.get("REMOTE_ADDR", ""))[:64],
            metadata={"title": cv.title[:200], "template_id": getattr(cv.template, "id", None)},
        )

    def perform_update(self, serializer):
        self.request._audit_skip_default = True
        cv = serializer.save()
        AuditLog.objects.create(
            event_type="cv.updated",
            actor=self.request.user,
            target_user=cv.user,
            action="update",
            target_model="cv",
            target_id=str(cv.id),
            path=getattr(self.request, "path", ""),
            ip_address=str(self.request.META.get("REMOTE_ADDR", ""))[:64],
            metadata={"title": cv.title[:200], "template_id": getattr(cv.template, "id", None)},
        )

    def perform_destroy(self, instance):
        self.request._audit_skip_default = True
        cv_id = instance.id
        user = instance.user
        instance.delete()
        AuditLog.objects.create(
            event_type="cv.deleted",
            actor=self.request.user,
            target_user=user,
            action="delete",
            target_model="cv",
            target_id=str(cv_id),
            path=getattr(self.request, "path", ""),
            ip_address=str(self.request.META.get("REMOTE_ADDR", ""))[:64],
            metadata={"cv_id": cv_id},
        )

    @extend_schema(description="Apercu live du CV pour le frontend (données + sections).")
    @action(detail=True, methods=["get"], url_path="preview")
    def preview(self, request, pk=None):
        cv = get_object_or_404(CV, pk=pk, user=request.user)
        serializer = self.get_serializer(cv)
        return Response(serializer.data)

    @extend_schema(description="Génère un PDF du CV (backend-side) et le renvoie en téléchargement.")
    @action(detail=True, methods=["post"], url_path="export/pdf")
    def export_pdf(self, request, pk=None):
        cv = get_object_or_404(CV, pk=pk, user=request.user)
        request._audit_skip_default = True

        buffer = io.BytesIO()
        pdf = canvas.Canvas(buffer, pagesize=A4)

        width, height = A4
        from reportlab.lib import colors

        def hex_to_rgb(value: str):
            v = (value or "").strip().lstrip("#")
            if len(v) != 6:
                return 0.12, 0.32, 0.58
            r = int(v[0:2], 16) / 255.0
            g = int(v[2:4], 16) / 255.0
            b = int(v[4:6], 16) / 255.0
            return r, g, b

        def wrap_text(text: str, max_chars: int = 90):
            words = (text or "").replace("\r", "").split()
            lines = []
            cur = ""
            for w in words:
                candidate = (cur + " " + w).strip()
                if len(candidate) <= max_chars:
                    cur = candidate
                else:
                    if cur:
                        lines.append(cur)
                    cur = w
            if cur:
                lines.append(cur)
            return lines

        accent = "#2d66d8"
        try:
            tmpl = cv.template
            accent = (tmpl.config or {}).get("accent_color", accent) if tmpl else accent
        except Exception:
            pass
        ar, ag, ab = hex_to_rgb(accent)

        dark_blue = colors.Color(max(0, ar - 0.12), max(0, ag - 0.12), max(0, ab - 0.12))
        light_blue = colors.Color(min(1, ar + 0.08), min(1, ag + 0.08), min(1, ab + 0.08))
        soft_blue = colors.Color(0.86, 0.92, 0.98)

        page_margin = 22
        content_w = width - (2 * page_margin)
        top = height - page_margin

        # Bandeau haut (style proche du modèle)
        header_h = 58
        left_header_w = content_w * 0.58
        right_header_w = content_w - left_header_w
        header_y = top - header_h

        pdf.setFillColor(dark_blue)
        pdf.rect(page_margin, header_y, left_header_w, header_h, stroke=0, fill=1)
        pdf.setFillColor(light_blue)
        pdf.rect(page_margin + left_header_w, header_y, right_header_w, header_h, stroke=0, fill=1)

        # Identité
        full_name = (cv.full_name or cv.title or "Nom complet").strip()
        parts = full_name.split()
        line1 = " ".join(parts[:2]) if parts else full_name
        line2 = " ".join(parts[2:]) if len(parts) > 2 else ""
        headline = (cv.headline or "Titre professionnel").strip()[:70]

        pdf.setFillColor(colors.white)
        pdf.setFont("Helvetica-Bold", 12)
        pdf.drawString(page_margin + 10, header_y + 35, line1[:28])
        if line2:
            pdf.drawString(page_margin + 10, header_y + 21, line2[:28])
            role_y = header_y + 7
        else:
            role_y = header_y + 15
        pdf.setFont("Helvetica", 8.3)
        pdf.drawString(page_margin + 10, role_y, headline[:45])

        # Contacts simulés (pour rendre le bloc visuellement proche)
        contact_y = header_y + 40
        pdf.setFont("Helvetica", 7.8)
        email = (getattr(cv.user, "email", "") or "email@domain.com")[:34]
        location = (cv.experiences.first().location if cv.experiences.exists() else "") or "Ville"
        phone = "+000000000"
        for item in [f"@ {email}", f"# {location[:26]}", f"* {phone}"]:
            pdf.drawString(page_margin + left_header_w + 10, contact_y, item)
            contact_y -= 11

        left_x = page_margin
        left_w = content_w * 0.58
        gap = 8
        right_x = left_x + left_w + gap
        right_w = content_w - left_w - gap
        left_y = header_y - 10
        right_y = header_y - 10

        def draw_section_title(x, y, w, title):
            pdf.setStrokeColor(dark_blue)
            pdf.setLineWidth(1)
            pdf.line(x, y, x + w, y)
            pdf.setFillColor(colors.black)
            pdf.setFont("Helvetica-Bold", 9)
            pdf.drawString(x, y - 10, title[:60])
            return y - 16

        # Colonne gauche: Profil
        left_y = draw_section_title(left_x, left_y, left_w, "PROFIL PROFESSIONNEL")
        pdf.setFont("Helvetica", 7.8)
        profile_lines = wrap_text(cv.summary or "Votre profil professionnel ici.", max_chars=110)[:7]
        for ln in profile_lines:
            pdf.drawString(left_x, left_y - 9, ln)
            left_y -= 9.5
        left_y -= 8

        # Grille 2 colonnes sous profil (comme le modèle)
        block_y = left_y
        col_gap = 10
        col_w = (left_w - col_gap) / 2
        col1_x = left_x
        col2_x = left_x + col_w + col_gap
        c1_y = block_y
        c2_y = block_y

        # Formation (colonne gauche)
        c1_y = draw_section_title(col1_x, c1_y, col_w, "FORMATION")
        pdf.setFont("Helvetica", 7.5)
        for edu in cv.educations.all().order_by("order")[:5]:
            date_txt = " - ".join([p for p in [edu.start_date, edu.end_date] if p])[:18]
            if date_txt:
                pdf.setFillColor(soft_blue)
                pdf.rect(col1_x, c1_y - 12, 44, 11, stroke=0, fill=1)
                pdf.setFillColor(colors.black)
                pdf.setFont("Helvetica-Bold", 6.8)
                pdf.drawString(col1_x + 2, c1_y - 9, date_txt)
            degree = (edu.degree or "").strip()[:44]
            school = (edu.school or "").strip()[:44]
            pdf.setFont("Helvetica-Bold", 7.2)
            pdf.drawString(col1_x + 48, c1_y - 4, degree or "Diplôme")
            pdf.setFont("Helvetica", 7)
            pdf.drawString(col1_x + 48, c1_y - 12, school or "Ecole")
            c1_y -= 18

        c1_y -= 4
        c1_y = draw_section_title(col1_x, c1_y, col_w, "COMPETENCES")
        pdf.setFont("Helvetica", 7.2)
        skills = list(cv.skills.all().order_by("order")[:10])
        for i, sk in enumerate(skills):
            prefix = "- "
            txt = f"{sk.name[:28]}{f' ({sk.level[:8]})' if sk.level else ''}"
            pdf.drawString(col1_x, c1_y - (i * 8), prefix + txt[:34])
        c1_y -= max(0, len(skills)) * 8 + 6

        # Colonne droite (gauche): domaines + outils + langues + centres
        c2_y = draw_section_title(col2_x, c2_y, col_w, "OUTILS INFORMATIQUES")
        pdf.setFont("Helvetica", 7.1)
        for i, tool in enumerate(cv.tools.all().order_by("order")[:8]):
            txt = f"- {tool.name[:26]}{f' / {tool.level[:8]}' if tool.level else ''}"
            pdf.drawString(col2_x, c2_y - (i * 8), txt)
        c2_y -= max(0, cv.tools.count()) * 8 + 6

        c2_y = draw_section_title(col2_x, c2_y, col_w, "LANGUES")
        pdf.setFont("Helvetica", 7.1)
        for i, lang in enumerate(cv.languages.all().order_by("order")[:6]):
            txt = f"- {lang.name[:20]}{f' ({lang.level[:10]})' if lang.level else ''}"
            pdf.drawString(col2_x, c2_y - (i * 8), txt)
        c2_y -= max(0, cv.languages.count()) * 8 + 6

        c2_y = draw_section_title(col2_x, c2_y, col_w, "CENTRES D'INTERET")
        pdf.setFont("Helvetica", 7.1)
        for i, it in enumerate(cv.interests.all().order_by("order")[:6]):
            pdf.drawString(col2_x, c2_y - (i * 8), f"- {it.name[:28]}")

        # Colonne droite: Experiences professionnelles
        right_y = draw_section_title(right_x, right_y, right_w, "EXPERIENCES PROFESSIONNELLES")
        for exp in cv.experiences.all().order_by("order")[:8]:
            date_txt = " - ".join([p for p in [exp.start_date, exp.end_date] if p])[:20]
            if date_txt:
                pdf.setFillColor(soft_blue)
                pdf.rect(right_x, right_y - 13, 52, 12, stroke=0, fill=1)
                pdf.setFillColor(colors.black)
                pdf.setFont("Helvetica-Bold", 6.8)
                pdf.drawString(right_x + 3, right_y - 10, date_txt)
            pdf.setFont("Helvetica-Bold", 7.6)
            title_line = (exp.role or "Poste")[:45]
            org_line = (exp.company or "Entreprise")[:45]
            pdf.drawString(right_x + 56, right_y - 4, f"{title_line} - {org_line}")
            right_y -= 12

            pdf.setFont("Helvetica", 7)
            bullets = []
            if exp.location:
                bullets.append(f"A {exp.location}")
            for ln in (exp.description or "").splitlines():
                if ln.strip():
                    bullets.append(ln.strip())
            if not bullets:
                bullets = ["Responsabilites principales et realisations."]
            for bl in bullets[:4]:
                wrapped = wrap_text(bl, max_chars=64)[:2]
                for wln in wrapped:
                    pdf.drawString(right_x + 56, right_y - 5, f"- {wln}")
                    right_y -= 8
            right_y -= 3

        pdf.showPage()
        pdf.save()
        buffer.seek(0)

        resp = HttpResponse(buffer.read(), content_type="application/pdf")
        resp["Content-Disposition"] = f'attachment; filename="cv_{cv.id}.pdf"'
        AuditLog.objects.create(
            event_type="cv.export_pdf",
            actor=request.user,
            target_user=cv.user,
            action="export_pdf",
            target_model="cv",
            target_id=str(cv.id),
            path=getattr(request, "path", ""),
            ip_address=str(request.META.get("REMOTE_ADDR", ""))[:64],
            metadata={"template_id": getattr(cv.template, "id", None)},
        )
        return resp

    @extend_schema(description="Upload photo CV (multipart).")
    @action(detail=True, methods=["post"], url_path="photo")
    def upload_photo(self, request, pk=None):
        cv = get_object_or_404(CV, pk=pk, user=request.user)
        request._audit_skip_default = True
        if "photo" not in request.FILES:
            return Response({"detail": "Champ 'photo' manquant."}, status=status.HTTP_400_BAD_REQUEST)
        cv.photo = request.FILES["photo"]
        cv.save(update_fields=["photo"])
        serializer = self.get_serializer(cv)
        AuditLog.objects.create(
            event_type="cv.photo_uploaded",
            actor=request.user,
            target_user=cv.user,
            action="upload_photo",
            target_model="cv",
            target_id=str(cv.id),
            path=getattr(request, "path", ""),
            ip_address=str(request.META.get("REMOTE_ADDR", ""))[:64],
            metadata={"photo_set": True},
        )
        return Response(serializer.data, status=status.HTTP_200_OK)
