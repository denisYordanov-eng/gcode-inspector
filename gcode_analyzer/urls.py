from django.urls import include, path
from rest_framework.routers import DefaultRouter

from gcode_analyzer.views import AnalyzerViewSet, ProgramViewSet

router = DefaultRouter()
router.register("programs", ProgramViewSet)
router.register("analysis", AnalyzerViewSet)

urlpatterns = [path("", include(router.urls))]
