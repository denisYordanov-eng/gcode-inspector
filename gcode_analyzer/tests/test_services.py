from django.test import SimpleTestCase

from gcode_analyzer.services import analyze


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
