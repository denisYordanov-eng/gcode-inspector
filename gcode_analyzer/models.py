from django.conf import settings
from django.db import models

from gcode_analyzer.utils import validate_positive_value


class MachineSize(models.Model):
    """
    Machine size.
    """

    name = models.CharField(max_length=100)
    x_axis = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[validate_positive_value],
    )
    y_axis = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[validate_positive_value],
    )
    z_axis = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[validate_positive_value],
    )

class Program(models.Model):
    """
    Program.
    """
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="programs",
        null=True,
    )
    name = models.CharField(max_length=200)
    file = models.FileField(upload_to="gcode/")
    uploaded_at = models.DateTimeField(auto_now_add=True)
    machine = models.ForeignKey(
        MachineSize,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="programs",
    )


class AnalysisResult(models.Model):
    """
    Analysis result.
    """

    program = models.OneToOneField(
        Program,
        on_delete=models.CASCADE,
        related_name="analysis",
    )
    lines_count = models.PositiveIntegerField()
    commands = models.JSONField()
    stock_size = models.JSONField()
    path_length = models.FloatField()
