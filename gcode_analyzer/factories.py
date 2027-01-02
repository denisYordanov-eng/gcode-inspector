import factory
from django.contrib.auth.models import User
from factory import SubFactory
from factory.django import DjangoModelFactory, FileField

from gcode_analyzer.models import AnalysisResult, MachineSize, Program


class UserFactory(DjangoModelFactory):
    """
    Factory for creating a User object.
    """

    class Meta:
        model = User

    username = factory.Sequence(lambda n: f"user{n}")

    @classmethod
    def _create(cls, model_class, *args, **kwargs):
        password = kwargs.pop("password", "test123")
        return model_class.objects.create_user(*args, password=password, **kwargs)


class ProgramFactory(DjangoModelFactory):
    """
    Factory for creating a Program object.
    """

    class Meta:
        model = Program

    name = factory.sequence(lambda n: f"Program{n}")
    file = FileField(filename="square.gcode", data=b"G1 X3 Y4\n")
    owner = SubFactory(UserFactory)


class AnalysisResultFactory(DjangoModelFactory):
    """
    Factory for creating a AnalysisResult object.
    """

    class Meta:
        model = AnalysisResult

    program = factory.SubFactory(ProgramFactory)
    lines_count = 1
    commands = {"G1": 1}
    stock_size = {"x": [0, 3], "y": [0, 4], "z": [0, 0]}
    path_length = 5.0


class MachineSizeFactory(DjangoModelFactory):
    """
    Factory for creating a Machine Size object.
    """

    class Meta:
        model = MachineSize

    name = "Test machine name"
    x_axis = 350.0
    y_axis = 250.0
    z_axis = 200.0
