import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from tests.integration_tests.base_test import BaseLoonTest

class TestLoonIO(BaseLoonTest):

    def test_print_primitives(self):
        """
        Tests if print function correctly casts primitives to string and concatenates them. 
        """

        code = """
        main() {
            print("Number: ", 42, ", Flag: ", true, ", Float: ", 3.14);
        }
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "Number: 42, Flag: true, Float: 3.14")

    def test_complex_objects_string_representation(self):
        """
        Tests string representation of complex objects (File, Directory, Enum).
        """

        code = """
        enum Status { OK }
        
        main() {
            f = File("/tmp/test.txt");
            d = Directory("/tmp/dir");
            e = Status.OK;
            
            print(f);
            print(d);
            print(e);
        }
        """
        output = self.run_and_capture_output(code)
        lines = output.split('\n')
        
        self.assertEqual(len(lines), 3)
        self.assertTrue(lines[0].startswith("<File: ") and "test.txt" in lines[0])
        self.assertTrue(lines[1].startswith("<Directory: ") and "dir" in lines[1])
        self.assertEqual(lines[2], "OK")

    @patch('builtins.input', return_value="100")
    def test_input_prompt_and_return_value(self, mock_input):
        """input builds the prompt, reads user data, and allows casting the result."""
        code = """
        main() {
            limit = input("Enter limit for ", 3, " files: ") as int;
            print("Result: ", limit + 50);
        }
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "Result: 150")
        mock_input.assert_called_once_with("Enter limit for 3 files: ")
    

class TestObjectStringRepresentation(BaseLoonTest):

    def setUp(self):
        self.test_dir = tempfile.TemporaryDirectory()
        self.base = Path(self.test_dir.name)
        self.base_str = str(self.base)
        for name in ["a.txt", "b.txt", "c.txt", "d.txt"]:
            (self.base / name).write_bytes(b"x")

    def tearDown(self):
        self.test_dir.cleanup()

    def test_file_repr_format(self):
        """File prints as <File: /full/path>."""
        path = str(self.base / "a.txt")
        code = f'main() {{ print(File("{path}")); }}'
        self.assertEqual(self.run_and_capture_output(code), f"<File: {path}>")

    def test_directory_repr_format(self):
        """Directory prints as <Directory: /full/path>."""
        path = str(self.base)
        code = f'main() {{ print(Directory("{path}")); }}'
        self.assertEqual(self.run_and_capture_output(code), f"<Directory: {path}>")

    def test_fileset_empty_repr(self):
        """Empty Fileset prints as <Fileset [empty]>."""
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").where($.path != $.path);
            print(fs);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "<Fileset [empty]>")

    def test_fileset_small_repr(self):
        """Fileset with <=3 elements prints all paths without ellipsis."""
        base = Path(self.test_dir.name)
        small_dir = base / "small"
        small_dir.mkdir()
        (small_dir / "a.txt").write_bytes(b"x")
        (small_dir / "b.txt").write_bytes(b"x")
        small_str = str(small_dir)
        code = f"""
        main() {{
            fs = Fileset("{small_str}");
            print(fs);
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertIn("<Fileset [2 elements]:", output)
        self.assertNotIn("...", output)

    def test_fileset_large_repr(self):
        """Fileset with >3 elements prints first 3 paths and ellipsis."""
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}");
            print(fs);
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertIn("<Fileset [4 elements]:", output)
        self.assertIn("...", output)

    def test_error_repr_includes_code_and_message(self):
        """Error printed in catch block includes code name and message."""
        code = """
        main() {
            try {
                x = 1 / 0;
            } catch (err == ArithmeticError) {
                print(err);
            }
        }
        """
        output = self.run_and_capture_output(code)
        self.assertIn("<Error [ArithmeticError]", output)
        self.assertIn("Division by zero", output)

    def test_error_repr_includes_message(self):
        """Error printed in catch block includes the error message."""
        code = """
        main() {
            try {
                x = 1 / 0;
            } catch (err == ArithmeticError) {
                print(err);
            }
        }
        """
        output = self.run_and_capture_output(code)
        self.assertIn("ArithmeticError", output)
        self.assertTrue(len(output) > len("<Error [ArithmeticError]>"))


if __name__ == '__main__':
    unittest.main()