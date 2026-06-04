import unittest
from unittest.mock import patch

from tests.integration_tests.test_loon_fs import _BaseLoonFSTest
from interpreter.exceptions import LoonError, SemanticError


class TestLoonFilesetProperties(_BaseLoonFSTest):

    def test_fileset_alphabetical_ordering(self):
        """Tests if Fileset stores and iterates elements in alphabetical order (based on path)."""

        code = f"""
        main() {{
            fs = Fileset("{self.base_str}", -1);

            foreach item in fs {{
                print(item.path);
            }}
        }}
        """
        output = self.run_and_capture_output(code)

        expected_order = sorted([
            str(self.file1.resolve()),
            str(self.subdir.resolve()),
            str(self.file2.resolve()),
            str(self.subsubdir.resolve()),
            str(self.file3.resolve())
        ])

        expected_output = "\n".join(expected_order)
        self.assertEqual(output, expected_output)

    def test_fileset_duplicate_resolution(self):
        """Tests if Fileset correctly resolves duplicates."""

        code = f"""
        main() {{
            # there are 3 files, but one of them is a symlink
            fs = Fileset("{self.base_str}", 0);
            print(fs.count);
        }}
        """
        output = self.run_and_capture_output(code).strip()
        self.assertEqual(output, "2")

    def test_fileset_attributes(self):
        """Tests .count, .size, and .allocated_size attributes."""
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}", -1);
            print(fs.count, "|", fs.size, "|", fs.allocated_size >= fs.size);
        }}
        """
        output = self.run_and_capture_output(code).strip()
        self.assertEqual(output, "5|24|true")

    def test_fileset_empty_on_invalid_paths(self):
        """
        Tests whether scanning is resolved correctly if folder doesn't exist
        or there's a file with the same name as our scanned folder.
        """

        code = f"""
        main() {{
            fs_ghost = Fileset("{self.base_str}/nowhere");
            fs_file = Fileset("{self.base_str}/file1.txt");

            print(fs_ghost.count, " ", fs_file.count);
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "0 0")

    def test_fileset_default_and_zero_depth(self):
        """Tests default scanning depth."""

        code = f"""
        main() {{
            fs_default = Fileset("{self.base_str}");
            fs_zero = Fileset("{self.base_str}", 0);

            print(fs_default.count, "|", fs_zero.count);
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "2|2")

    def test_fileset_positive_depth(self):
        """Tests positive scanning depth."""

        code = f"""
        main() {{
            fs_depth_1 = Fileset("{self.base_str}", 1);
            print(fs_depth_1.count);
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "4")

    def test_fileset_infinite_depth(self):
        """Tests scanning with no depth limit."""

        code = f"""
        main() {{
            fs_infinite = Fileset("{self.base_str}", -1);
            print(fs_infinite.count);
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "5")

    def test_fileset_max_depth_validation(self):
        """Tests invalid depth limit."""
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}", -5);
        }}
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)

        self.assertEqual(context.exception.code.item_name, "ValueError")
        self.assertIn("cannot be less than -1", context.exception.msg)

    @patch('interpreter.loon_types.InterpreterConfig.max_scan_depth', 1)
    def test_fileset_recursion_depth_below_the_limit(self):
        """
        Tests if recursion limit is respected (limit is set to 1, user requests depth = 1).
        """

        code = f"""
        main() {{
            fs = Fileset("{self.base_str}", 1);
            print(fs.count);
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "4")

    @patch('interpreter.loon_types.InterpreterConfig.max_scan_depth', 1)
    def test_fileset_recursion_limit_exceeded(self):
        """
        Tests if recursion limit is respected (limit is set to 1, user requests depth = -1).
        """

        code = f"""
        main() {{
            fs = Fileset("{self.base_str}", -1);
        }}
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)

        self.assertEqual(context.exception.code.item_name, "LimitExceeded")
        self.assertIn("Maximum directory scanning depth (1)", context.exception.msg)


if __name__ == '__main__':
    unittest.main()
