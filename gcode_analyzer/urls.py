from django.urls import include, path
from rest_framework.routers import DefaultRouter

from gcode_analyzer.views import AnalyzerViewSet, MachineViewSet, ProgramViewSet

router = DefaultRouter()
router.register("machines", MachineViewSet)
router.register("programs", ProgramViewSet)
router.register("analysis", AnalyzerViewSet)

urlpatterns = [path("", include(router.urls))]
