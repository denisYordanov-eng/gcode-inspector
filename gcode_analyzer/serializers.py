from rest_framework import serializers

from gcode_analyzer.models import Program, AnalysisResult


class AnalysisResultSerializer(serializers.ModelSerializer):
    """
    Analysis result Serializer.
    """

    class Meta:
        model = AnalysisResult
        fields = "__all__"


class ProgramSerializer(serializers.ModelSerializer):
    """
    Command Serializer.
    """

    analysis = AnalysisResultSerializer(read_only=True)

    class Meta:
        model = Program
        fields = ["id", "name", "file", "uploaded_at", "analysis"]
        read_only_fields = ["uploaded_at"]
