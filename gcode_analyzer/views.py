from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet

from gcode_analyzer.models import Program, AnalysisResult
from gcode_analyzer.serializers import ProgramSerializer, AnalysisResultSerializer
from gcode_analyzer.services import analyze, analyze_program
from gcode_analyzer.utils import AnalysisPagination


class ProgramViewSet(ModelViewSet):
    """
    ProgramViewSet class.
    """

    queryset = Program.objects.all().select_related("analysis")
    serializer_class = ProgramSerializer

    def perform_create(self, serializer):
        program = serializer.save()
        analyze_program(program)

    @action(detail=True, methods=["GET"])
    def analysis(self, request, pk=None):
        program = self.get_object()
        return Response(AnalysisResultSerializer(program).data)


class AnalyzerViewSet(ModelViewSet):
    """
    AnalyzerViewSet class.
    """

    queryset = AnalysisResult.objects.all().select_related("program")
    serializer_class = AnalysisResultSerializer
    pagination_class = AnalysisPagination
