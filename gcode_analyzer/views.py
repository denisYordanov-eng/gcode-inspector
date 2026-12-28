from rest_framework.decorators import action
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet, ReadOnlyModelViewSet

from gcode_analyzer.models import AnalysisResult, MachineSize, Program
from gcode_analyzer.serializers import (
    AnalysisResultSerializer,
    MachineSerializer,
    ProgramSerializer,
)
from gcode_analyzer.services import analyze_program
from gcode_analyzer.utils import AnalysisPagination


class ProgramViewSet(ModelViewSet):
    """
    ProgramViewSet class.
    """

    queryset = (Program.objects.select_related("analysis","machine")
                .order_by("-uploaded_at"))
    serializer_class = ProgramSerializer

    def perform_create(self, serializer):
        program = serializer.save()
        analyze_program(program)

    def perform_update(self, serializer):
        program = serializer.save()
        if "file" in serializer.validated_data:
            analyze_program(program)
            serializer.instance = Program.objects.select_related("analysis").get(
                pk=program.pk
            )

    @action(detail=True, methods=["GET"])
    def analysis(self, request, pk=None):
        program = self.get_object()
        try:
            result = program.analyze()
        except AnalysisResult.DoesNotExist:
            raise NotFound("No result found for this program.")
        return Response(AnalysisResultSerializer(result).data)


class AnalyzerViewSet(ReadOnlyModelViewSet):
    """
    AnalyzerViewSet class.
    """

    queryset = AnalysisResult.objects.select_related("program__machine")
    serializer_class = AnalysisResultSerializer
    pagination_class = AnalysisPagination

class MachineViewSet(ModelViewSet):
    """
    MachineViewSet class.
    """
    queryset = MachineSize.objects.all()
    serializer_class = MachineSerializer