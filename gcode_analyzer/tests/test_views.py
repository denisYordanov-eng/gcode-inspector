import tempfile

from django.contrib.auth.models import User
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
        super().setUp()
        self.user = User.objects.create_user("test", password="test123")
        self.client.force_authenticate(user=self.user)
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

    def test_the_owner_cannot_be_set_by_other(self) -> None:
        """
        Test that a client can't choose the owner of a program:
        the extra owner field is ignored,and the program belongs to the logged-in
        user.
        """

        other = User.objects.create_user(username="other", password="test123")
        self.program["owner"] = other.id

        res = self.client.post(self.URL_FOR_POST_LIST_PROGRAMS, data=self.program)

        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Program.objects.get(pk=res.json()["id"]).owner, self.user)

    def test_list_programs(self) -> None:
        """
        Test GET programs list
        """

        ProgramFactory.create_batch(2, owner=self.user)

        result = self.client.get(self.URL_FOR_POST_LIST_PROGRAMS)

        self.assertEqual(result.status_code, status.HTTP_200_OK)
        result_json = result.json()
        self.assertEqual(len(result_json), 2)

    def test_patch_program(self) -> None:
        """
        Test PATCH program.
        """

        program = ProgramFactory(owner=self.user, file__data=self.SQUARE_GCODE)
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

        program = ProgramFactory.create(owner=self.user)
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

        program = ProgramFactory.create(owner=self.user)
        payload = {"name": "x"}
        res = self.client.put(f"/programs/{program.id}/", data=payload)
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_delete_program(self) -> None:
        """
        Test should delete existing program.
        """

        program = ProgramFactory.create(owner=self.user)

        res = self.client.delete(f"/programs/{program.id}/")
        self.assertEqual(res.status_code, status.HTTP_204_NO_CONTENT)
        count = Program.objects.all().count()
        self.assertEqual(count, 0)

    def test_filter_program_by_name(self) -> None:
        """
        Test filtering program by name.
        """

        first_program = ProgramFactory.create(
            name="test_first_program",
            owner=self.user
        )
        second_program = ProgramFactory.create(
            name="test_second_program",
            owner=self.user
        )

        res = self.client.get(
            f"{self.URL_FOR_POST_LIST_PROGRAMS}?name=test_first_program"
        )

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        res_json = res.json()
        results = res_json["results"] if isinstance(res_json, dict) else res_json
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["name"], first_program.name)
        self.assertNotIn(second_program.id, [p["id"] for p in results])

    def test_filter_does_not_leaks_other_programs(self) -> None:
        """
        Test that other user cannot filter by other programs that are not the
        user's work.
        """

        other = User.objects.create_user("other user", password="test123")
        ProgramFactory.create(name="other_program", owner=other)

        res = self.client.get(f"{self.URL_FOR_POST_LIST_PROGRAMS}?name=other_program")

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.json(), [])


class MachineTests(APITestCase):
    """
    Test machines.
    """

    URL_FOR_LIST_POST_MACHINE = "/machines/"

    def setUp(self):
        super().setUp()
        self.user = User.objects.create_user(
            "test_boss",
            password="test123",
            is_staff=True
        )
        self.client.force_authenticate(user=self.user)

    def test_create_machine(self) -> None:
        """
        Test creating machine.
        """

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

        res = self.client.put(
            f"{self.URL_FOR_LIST_POST_MACHINE}{machine.id}/", data=payload)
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

        res = self.client.delete(f"{self.URL_FOR_LIST_POST_MACHINE}{machine.id}/")
        count_after = MachineSize.objects.all().count()
        self.assertEqual(res.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(count_after, 0)

    def test_filtering_by_machine(self) -> None:
        """
        Test filtering by machine.
        """

        machine_one = MachineSizeFactory.create(name="test_machine_one")
        machine_two = MachineSizeFactory.create()

        res = self.client.get(
            f"{self.URL_FOR_LIST_POST_MACHINE}?name=test_machine_one"
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        res_json = res.json()
        results = res_json["results"] if isinstance(res_json, dict) else res_json
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["name"], machine_one.name)
        self.assertNotIn(machine_two.id, [m["id"] for m in results])


class AuthTests(APITestCase):
    """
    Test authentication.
    """

    API_TOKEN_URL = "/api/token/"
    API_TOKEN_REFRESH_URL = "/api/token/refresh/"

    def setUp(self) -> None:
        super().setUp()

    def test_endpoints_require_authentication(self) -> None:
        """
        Test endpoint requires authentication.
        """

        cases = [
            ("get", ProgramTest.URL_FOR_POST_LIST_PROGRAMS),
            ("post", ProgramTest.URL_FOR_POST_LIST_PROGRAMS),
            ("get", f"{ProgramTest.URL_FOR_POST_LIST_PROGRAMS}1/"),
            ("put", f"{ProgramTest.URL_FOR_POST_LIST_PROGRAMS}1/"),
            ("patch", f"{ProgramTest.URL_FOR_POST_LIST_PROGRAMS}1/"),
            ("delete", f"{ProgramTest.URL_FOR_POST_LIST_PROGRAMS}1/"),
            ("get", f"{ProgramTest.URL_FOR_POST_LIST_PROGRAMS}1/analysis/"),
            ("get", f"{MachineTests.URL_FOR_LIST_POST_MACHINE}"),
            ("post", f"{MachineTests.URL_FOR_LIST_POST_MACHINE}"),
            ("delete", f"{MachineTests.URL_FOR_LIST_POST_MACHINE}1/"),
        ]
        for method, url in cases:
            with self.subTest(method=method, url=url):
                res = getattr(self.client, method)(url)
                self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_token_valid_credentials(self) -> None:
        """
        Test valid credentials.
        """
        User.objects.create_user("test", password="password123")
        payload = {
            "username": "test",
            "password": "password123",
        }
        res = self.client.post(self.API_TOKEN_URL, payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("access", res.json())
        self.assertIn("refresh", res.json())

    def test_token_wrong_password(self) -> None:
        """
        Test token with wrong password.
        """

        User.objects.create_user("test", password="test123")
        payload = {
            "username": "test",
            "password": "password123",
        }
        res = self.client.post(self.API_TOKEN_URL, payload, format="json")
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_access_with_token(self) -> None:
        """
        Test access with token.
        """

        User.objects.create_user("test", password="test123")
        payload = {
            "username": "test",
            "password": "test123",
        }
        token = self.client.post(
            self.API_TOKEN_URL, payload, format="json").json()["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        res = self.client.get(ProgramTest.URL_FOR_POST_LIST_PROGRAMS)
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_invalid_token_rejected(self) -> None:
        """
        Test invalid token rejected access.
        """

        self.client.credentials(HTTP_AUTHORIZATION="Bearer not-a-real-token")
        res = self.client.get(ProgramTest.URL_FOR_POST_LIST_PROGRAMS)
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_refresh_token_returns_new_access(self) -> None:
        """
        Test refresh token returns a new access.
        """

        User.objects.create_user("test", password="test123")
        payload = {
            "username": "test",
            "password": "test123",
        }
        refresh = self.client.post(
            self.API_TOKEN_URL, data=payload, format="json").json()["refresh"]
        res = self.client.post(self.API_TOKEN_REFRESH_URL,
                               data={"refresh": refresh}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("access", res.json())


class MachinePermissionTests(APITestCase):

    def setUp(self) -> None:
        super().setUp()
        self.user = User.objects.create_user("test", password="test123")
        self.client.force_authenticate(user=self.user)

    def test_regular_user_cannot_create_machine(self) -> None:
        """
        Normal user cannot create machine.
        """

        payload = {
            "name": "test_machine",
            "x_axis": 250,
            "y_axis": 250,
            "z_axis": 250,
        }
        res = self.client.post(
            MachineTests.URL_FOR_LIST_POST_MACHINE,
            payload,
            format="json"
        )
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_regular_user_could_see_machines(self) -> None:
        """
        Regular user can see machines.
        """

        MachineSizeFactory.create()
        res = self.client.get(MachineTests.URL_FOR_LIST_POST_MACHINE)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
