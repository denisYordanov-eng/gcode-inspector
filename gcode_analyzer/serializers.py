from rest_framework import serializers

from gcode_analyzer import services
from gcode_analyzer.models import AnalysisResult, MachineSize, Program


class AnalysisResultSerializer(serializers.ModelSerializer):
    """
    Analysis result Serializer.
    """
    warnings = serializers.SerializerMethodField()

    class Meta:
        model = AnalysisResult
        fields = [
            "program",
            "lines_count",
            "commands",
            "stock_size",
            "path_length",
            "warnings",
        ]

    def get_warnings(self, obj) -> list[str]:
        """
        Returns the list of warnings associated with the given object.
        """

        machine = obj.program.machine
        if machine is None:
            return []
        limits = services.machine_limits(machine)
        return services.check_limits(obj.stock_size, limits)


class MachineSerializer(serializers.ModelSerializer):
    """
    Machine Serializer.
    """

    class Meta:
        model = MachineSize
        fields = ["id", "name", "x_axis", "y_axis", "z_axis"]


class ProgramSerializer(serializers.ModelSerializer):
    """
    Program Serializer.
    """

    analysis = AnalysisResultSerializer(read_only=True)
    machine = MachineSerializer(read_only=True)
    machine_id = serializers.PrimaryKeyRelatedField(
        queryset=MachineSize.objects.all(),
        source="machine",
        write_only=True,
        required=False,
        allow_null=True,
    )

    class Meta:
        model = Program
        fields = [
            "id",
            "name",
            "file",
            "uploaded_at",
            "analysis",
            "machine",
            "machine_id",
        ]
        read_only_fields = ["uploaded_at"]
