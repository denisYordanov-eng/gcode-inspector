import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from gcode_analyzer.factories import (
    AnalysisResultFactory,
    MachineSizeFactory,
    ProgramFactory,
)
from gcode_analyzer.models import MachineSize, Program


class ProgramTest(APITestCase):
    """
    Tests for Program Serializer.
    """

    URL_FOR_POST_LIST_PROGRAMS = "/programs/"
    SQUARE_GCODE = b"G90\nG0 X0 Y0 Z5\nG1 Z-1 F100\nG1 X10 Y0\nG1 X10 Y10\nM30\n"

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        media = override_settings(MEDIA_ROOT=tmp.name)
        media.enable()
        self.addCleanup(media.disable)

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
        self.assertIn(
            "square",
            data["file"],
        )
        self.assertTrue(data["file"].endswith("square.gcode"))
        self.assertEqual(data["analysis"]["lines_count"], 6)
        self.assertAlmostEqual(data["analysis"]["path_length"], 31.0)

    def test_list_programs(self) -> None:
        """
        Test GET programs list
        """

        ProgramFactory.create_batch(2)

        result = self.client.get(self.URL_FOR_POST_LIST_PROGRAMS)

        self.assertEqual(result.status_code, status.HTTP_200_OK)
        result_json = result.json()
        self.assertEqual(len(result_json), 2)

    def test_patch_program(self) -> None:
        """
        Test PATCH program.
        """

        program = ProgramFactory(file__data=self.SQUARE_GCODE)
        AnalysisResultFactory(program=program, path_length=31.0)
        old_file_name = program.file.name

        payload = {"name": "triangle test"}

        res = self.client.patch(f"/programs/{program.id}/", data=payload)

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        result_json = res.json()
        self.assertEqual(result_json["name"], "triangle test")
        self.assertAlmostEqual(result_json["analysis"]["path_length"], 31.0)

        program.refresh_from_db()
        self.assertEqual(program.name, "triangle test")
        self.assertEqual(program.file, old_file_name)

    def test_put_program(self) -> None:
        """
        Test should put name and file successfully.
        """

        program = ProgramFactory.create()
        payload = {
            "name": "triangle test",
            "file": SimpleUploadedFile("triangle.gcode", b"G1 X3 Y4\n"),
        }

        res = self.client.put(f"/programs/{program.id}/", data=payload)

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.json()
        self.assertEqual(data["name"], "triangle test")
        self.assertIn("triangle", data["file"])
        self.assertAlmostEqual(data["analysis"]["path_length"], 5.0)
        self.assertEqual(data["analysis"]["lines_count"], 1)

    def test_put_program_should_fail(self) -> None:
        """
        Test should fail putting only name into existing program.
        """

        program = ProgramFactory.create()
        payload = {"name": "x"}
        res = self.client.put(f"/programs/{program.id}/", data=payload)
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_delete_program(self) -> None:
        """
        Test should delete existing program.
        """

        program = ProgramFactory.create()

        res = self.client.delete(f"/programs/{program.id}/")
        self.assertEqual(res.status_code, status.HTTP_204_NO_CONTENT)
        count = Program.objects.all().count()
        self.assertEqual(count, 0)


class MachineTests(APITestCase):
    URL_FOR_LIST_POST_MACHINE = "/machines/"

    def test_create_machine(self) -> None:
        payload = {
            "name": "test machine",
            "x_axis": 350.00,
            "y_axis": 250.00,
            "z_axis": 200.00,
        }

        res = self.client.post(self.URL_FOR_LIST_POST_MACHINE,
                               data=payload,
                               format="json"
                               )

        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        data = res.json()
        self.assertEqual(data["name"], payload["name"])
        self.assertEqual(data["x_axis"], payload["x_axis"])
        self.assertEqual(data["y_axis"], payload["y_axis"])
        self.assertEqual(data["z_axis"], payload["z_axis"])

    def test_patch_machine(self) -> None:
        """
        Test partial update using patch method.
        """

        machine = MachineSizeFactory.create()
        payload = {
            "name": "test name machine",
        }
        res = self.client.patch(f"/machines/{machine.id}/", data=payload)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.json()
        self.assertEqual(data["name"], payload["name"])

    def test_put_machine(self) -> None:
        """
        Test update machine using put method.
        """

        machine = MachineSizeFactory.create()
        payload = {
            "name": "test new name machine",
            "x_axis": 400.00,
            "y_axis": 300.00,
            "z_axis": 250.00,
        }

        res = self.client.put(f"/machines/{machine.id}/", data=payload)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.json()
        self.assertEqual(data["name"], payload["name"])
        self.assertEqual(data["x_axis"], payload["x_axis"])
        self.assertEqual(data["y_axis"], payload["y_axis"])

    def test_delete_machine(self) -> None:
        """
        Test deleting machine.
        """

        machine = MachineSizeFactory.create()
        count_before = MachineSize.objects.all().count()
        self.assertEqual(count_before, 1)

        self.client.delete(f"/machines/{machine.id}/")
        count_after = MachineSize.objects.all().count()
        self.assertEqual(count_after, 0)
