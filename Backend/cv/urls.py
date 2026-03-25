from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import CVTemplatesListView, CVViewSet

router = DefaultRouter()
router.register(r"cvs", CVViewSet, basename="cv")

urlpatterns = [
    path("templates/", CVTemplatesListView.as_view(), name="cv-templates"),
    path("", include(router.urls)),
]

