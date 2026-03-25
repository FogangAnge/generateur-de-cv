from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import PortfolioTemplatesListView, PortfolioViewSet

router = DefaultRouter()
router.register(r"portfolios", PortfolioViewSet, basename="portfolio")

urlpatterns = [
    path("templates/", PortfolioTemplatesListView.as_view(), name="portfolio-templates"),
    path("", include(router.urls)),
]

