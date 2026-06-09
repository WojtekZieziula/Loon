import unittest

from tests.integration_tests.base_test import BaseLoonTest
from interpreter.exceptions import SemanticError
from parser.parser import ParseError


class TestLoonEnum(BaseLoonTest):

    def test_enum_global_only_declaration(self):
        """Enum definition inside a function raises ParseError."""

        code = """
        main() {
            enum Color { RED }
        }
        """
        with self.assertRaises(ParseError) as context:
            self.run_script(code)
        self.assertIn("Syntax Error", str(context.exception))

    def test_enum_dot_notation_access(self):
        """Enum items are accessed via dot notation."""

        code = """
        enum Direction { NORTH, SOUTH, EAST, WEST }
        main() {
            d = Direction.NORTH;
            print(d as string);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "NORTH")

    def test_enum_reassignment_success(self):
        """Tests that reassignment to the same enum type works."""
        
        code = """
        enum Status { OK, ERROR }
        main() {
            val = Status.OK;
            val = Status.ERROR;
            print(val);
        }
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "ERROR")

    def test_enum_redefinition_raises_semantic_error(self):
        """Defining an enum with the same name as a built-in identifier raises SemanticError."""

        code = """
        enum Error { OK }
        main() {}
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("Redefinition of built-in identifier: 'Error'", str(context.exception))


if __name__ == '__main__':
    unittest.main()
