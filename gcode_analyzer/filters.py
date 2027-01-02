import django_filters
from django_filters import rest_framework as filters

from gcode_analyzer.models import MachineSize, Program


class MachineFilter(django_filters.FilterSet):
    """
    Filter for searching machines by name.
    """

    name = filters.CharFilter(field_name="name", lookup_expr="icontains")

    class Meta:
        model = MachineSize
        fields = ["name"]


class ProgramFilter(django_filters.FilterSet):
    """
    Filter for searching programs by name.
    """

    name = filters.CharFilter(field_name="name", lookup_expr="icontains")

    class Meta:
        model = Program
        fields = ["name"]
