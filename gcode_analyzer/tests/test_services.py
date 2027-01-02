import math

from django.test import SimpleTestCase

from gcode_analyzer import services
from gcode_analyzer.factories import MachineSizeFactory
from gcode_analyzer.services import analyze, check_limits


class TestServices(SimpleTestCase):
    """
    Tests for gcode_validator.gcode_analyzer.services.
    """

    def test_modal_motion(self) -> None:
        """
        Tests that the modal motion function works.
        """

        result = analyze("G1 X10\nX20 Y5\n")
        self.assertEqual(result["stock_size"]["x"], (10, 20))

    def test_sample_command(self) -> None:
        """
        Tests that the sample command function works.
        """

        sample = "G90\nG0 X0 Y0 Z5\nG1 Z-1 F100\nG1 X10 Y0\nG1 X10 Y10\nM30\n"
        result = analyze(sample)

        self.assertEqual(result["lines"], 6)
        self.assertEqual(result["commands"]["G1"], 3)
        self.assertEqual(result["stock_size"]["z"], (-1, 5))
        self.assertAlmostEqual(result["path_length"], 31.0)

    def test_diagonal_length(self) -> None:
        """
        Tests that the diagonal length function works.
        """

        result = analyze("G1 X3 Y4\n")
        self.assertAlmostEqual(result["path_length"], 5.0)

    def test_arc_quater_circle_g3(self) -> None:
        result = analyze("G0 X10 Y0\nG3 X0 Y10 I-10 J0\n")
        self.assertAlmostEqual(result["path_length"], 10 + 5 * math.pi, places=2)

    def test_arc_quater_circle_g2(self) -> None:
        result = analyze("G0 X0 Y10\nG2 X10 Y0 I0 J-10\n")
        self.assertAlmostEqual(result["path_length"], 10 + 5 * math.pi, places=2)

    def test_arc_full_circle(self) -> None:
        result = analyze("G0 X10 Y0\nG2 I-10 J0\n")
        self.assertAlmostEqual(result["path_length"], 10 + 20 * math.pi, places=2)


class TestMachineSizes(SimpleTestCase):

    def test_stock_fits_case(self):
        """
        Tests that the stock size is smaller than the machine size.
        """

        stock_size = {"x": (0, 10), "y": (0, 10), "z": (0, 10)}
        machine_size = {"x": 300, "y": 300, "z": 100}
        output = check_limits(stock_size, machine_size)

        self.assertEqual(output, [])

    def test_stock_size_x_is_bigger_than_machine_size(self):
        """
        Tests that the stock size is bigger than the machine size.
        """

        stock_size = {"x": (0, 350), "y": (0, 10), "z": (0, 10)}
        machine_size = {"x": 300, "y": 300, "z": 100}

        outcome = check_limits(stock_size, machine_size)
        self.assertIn("X", outcome[0])

    def test_method_uses_span_not_max(self) -> None:
        """
        From -50 to 250 = 300 => it fits in the machine size.
        """

        stock_size = {"x": (-50, 250), "y": (0, 10), "z": (0, 10)}
        machine_size = {"x": 300, "y": 300, "z": 100}

        res = check_limits(stock_size, machine_size)
        self.assertEqual(res, [])

    def test_machine_limits(self) -> None:
        """
        Test machine size limits method.
        """

        machine = MachineSizeFactory.build()

        res = services.machine_limits(machine)

        self.assertEqual(res, {"x": 350.00, "y": 250.00, "z": 200.00})
