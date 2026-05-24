import unittest
from unittest.mock import patch
from tests.integration_tests.base_test import BaseLoonTest

class TestLoonIO(BaseLoonTest):

    def test_print_multiple_arguments_and_types(self):
        """
        Tests if 'print' function correctly casts to string and concatenates 
        arguments of various primitive types.
        """

        code = """
        main() {
            print("Number: ", 42, ", Flag: ", true, ", Float: ", 3.14);
        }
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "Number: 42, Flag: true, Float: 3.14")

    @patch('builtins.input', return_value="100")
    def test_input_prompt_and_return_value(self, mock_input):
        """
        Tests if 'input' correctly builds the prompt, reads user data, 
        and allows casting the result.
        """

        code = """
        main() {
            limit = input("Enter limit for ", 3, " files: ") as int;
            print("Result: ", limit + 50);
        }
        """
        output = self.run_and_capture_output(code)
        # calculation check
        self.assertEqual(output, "Result: 150")
        # prompt output check
        mock_input.assert_called_once_with("Enter limit for 3 files: ")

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

if __name__ == '__main__':
    unittest.main()