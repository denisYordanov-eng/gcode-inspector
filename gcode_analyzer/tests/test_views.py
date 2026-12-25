import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from gcode_analyzer.serializers import ProgramSerializer


@override_settings(MEDIA_ROOT=tempfile.mkdtemp())
class ProgramTest(APITestCase):
    """
    Tests for Program Serializer.
    """

    URL_FOR_POST_LIST_PROGRAMS = "/programs/"

    def setUp(self):
        self.program = {
            "name": "square test",
            "file": SimpleUploadedFile(
                "square.gcode",
                b"G90\nG0 X0 Y0 Z5\nG1 Z-1 F100\nG1 X10 Y0\nG1 X10 Y10\nM30\n",
            ),
        }

    def test_post_program(self) -> None:
        """
        Test POST program
        """

        payload = self.program

        response = self.client.post(self.URL_FOR_POST_LIST_PROGRAMS, data=payload)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        data = response.json()
        self.assertTrue(data["file"].endswith("square.gcode"))
        self.assertEqual(data["analysis"]["lines_count"], 6)
        self.assertAlmostEqual(data["analysis"]["path_length"], 31.0)
