from django.db import models


class Program(models.Model):
    name = models.CharField(max_length=200)
    file = models.FileField(upload_to='gcode/')
    uploaded_at = models.DateTimeField(auto_now_add=True)


class AnalysisResult(models.Model):
    Program = models.OneToOneField(Program,
                                   on_delete=models.CASCADE,
                                   related_name='analysis',
                                   )
    lines_count = models.PositiveIntegerField()
    commands = models.JSONField()
    stock_size = models.JSONField()
    path_length = models.FloatField()
