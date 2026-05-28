import unittest
from parser.parser import ParseError
from interpreter.exceptions import SemanticError
from tests.integration_tests.base_test import BaseLoonTest


class TestLoonCore(BaseLoonTest):
    """
    Tests that verify key Loon's concepts.
    """

    # =========================================================================
    # VARIABLES
    # =========================================================================

    def test_variable_declaration_without_initialization_is_rejected(self):
        """Loon doesn't allow variable declaration without initialization."""
        code = """
        main() {
            int x;
        }
        """
        with self.assertRaises(ParseError):
            self.run_script(code)

    def test_no_global_variable_scope(self):
        """Loon doesn't have global scope for variables."""
        code = """
        x = 5;
        main() { }
        """
        with self.assertRaises(ParseError):
            self.run_script(code)

    def test_variable_not_visible_outside_its_block(self):
        """Variable declared in an inner block isn't visible outside."""
        code = """
        main() int {
            x = 5;
            {
                y = x - 2;
            }
            return y;
        }
        """
        with self.assertRaises(SemanticError) as ctx:
            self.run_script(code)
        self.assertIn("undeclared variable: 'y'", str(ctx.exception))

    def test_no_variable_shadowing(self):
        """Assigning to an existing variable in a nested block modifies the outer variable."""
        code = """
        main() {
            a = 10;
            if (a == 10) {
                a = 20;
            }
            print(a);
        }
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "20")

    def test_type_inference_from_literal(self):
        """Variables get their type inferred from the assigned literal."""
        code = """
        main() {
            i = 42;
            f = 3.14;
            s = "hello";
            b = true;
            print(i is int);
            print(f is float);
            print(s is string);
            print(b is bool);
        }
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "true\ntrue\ntrue\ntrue")

    def test_type_inference_for_complex_types(self):
        """Variable type is inferred for complex types."""
        code = """
        enum Color { RED, GREEN }
        main() {
            f = File("/tmp/test.txt");
            d = Directory("/tmp");
            fs = Fileset("/tmp");
            e = Color.RED;
            print(f is File);
            print(d is Directory);
            print(fs is Fileset);
            print(e is Color);
        }
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "true\ntrue\ntrue\ntrue")

    def test_type_inference_from_function_return(self):
        """Variable type is inferred from function result."""
        code = """
        add(int a, int b) int {
            return a + b;
        }
        main() {
            result = add(3, 4);
            print(result is int);
        }
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "true")

    def test_type_inference_from_expression(self):
        """Variable type is inferred from expression."""
        code = """
        main() {
            x = 10 as float;
            print(x is float);
            print(x is int);
        }
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "true\nfalse")

    def test_type_freezing(self):
        """Data type is once set and cannot be changed"""
        code = """
        main() {
            x = 10;
            y = x as string;
            x = y;
        }
        """
        with self.assertRaises(SemanticError) as ctx:
            self.run_script(code)
        self.assertIn("cannot assign 'string' to variable 'x' of type 'int'", str(ctx.exception))

    def test_inner_block_can_access_outer_variable(self):
        """Variable from an outer block is visible in all nested inner blocks."""
        code = """
        main() int {
            x = 5;
            {
                y = x - 2;
            }
            return x;
        }
        """
        self.run_script(code)

    # =========================================================================
    # PROGRAM STRUCTURE
    # =========================================================================

    def test_nested_function_definition_is_rejected(self):
        """Nested functions are not allowed."""
        code = """
        main() {
            inner() {
                x = 1;
            }
        }
        """
        with self.assertRaises(ParseError):
            self.run_script(code)

    def test_nested_enum_definition_is_rejected(self):
        """Enum definitions cannot be placed inside functions."""
        code = """
        main() {
            enum Color { RED }
        }
        """
        with self.assertRaises(ParseError):
            self.run_script(code)


if __name__ == '__main__':
    unittest.main()
