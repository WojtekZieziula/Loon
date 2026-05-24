import unittest
from interpreter.exceptions import SemanticError, LoonRuntimeError
from tests.integration_tests.base_test import BaseLoonTest

class TestLoonTyping(BaseLoonTest):
    
    def test_primitive_types_initialization_and_reassignment(self):
        """
        Tests if primitive types can be initialized and reassigned with values of the same type.
        """
        code = """
        main() {
            # int
            a = 10;
            a = 20;
            
            # float
            b = 3.14;
            b = 0.99;
            
            # bool
            c = true;
            c = false;
            
            # string
            d = "text";
            d = "other text";
            
            print(a, " ", b, " ", c, " ", d);
        }
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "20 0.99 false other text")

    def test_type_mismatches(self):
        """
        Tests various type mismatch scenarios.
        """

        test_cases = [
            # primitives vs primitives
            ("10", "20.5", "cannot assign 'float' to variable 'x' of type 'int'", ""),
            ("true", "1", "cannot assign 'int' to variable 'x' of type 'bool'", ""),
    
            # primitives vs complex
            ("10", "File(\"test.txt\")", "cannot assign 'File' to variable 'x' of type 'int'", ""),
            ("File(\"test.txt\")", "10", "cannot assign 'int' to variable 'x' of type 'File'", ""),
            ("Fileset(\".\")", "\"text\"", "cannot assign 'string' to variable 'x' of type 'Fileset'", ""),
            
            # complex vs complex
            ("File(\"a.txt\")", "Directory(\"b\")", "cannot assign 'Directory' to variable 'x' of type 'File'", ""),
            ("Fileset(\".\")", "Directory(\"b\")", "cannot assign 'Directory' to variable 'x' of type 'Fileset'", ""),
            
            # enum vs primitives
            ("Color.RED", "10", "cannot assign 'int' to variable 'x' of type 'Color'", "enum Color {RED, BLUE}"),
            ("10", "Color.RED", "cannot assign 'Color' to variable 'x' of type 'int'", "enum Color {RED, BLUE}"),
            
            # enum vs complex
            ("Color.RED", "File(\"t.txt\")", "cannot assign 'File' to variable 'x' of type 'Color'", "enum Color {RED, BLUE}"),
            ("Fileset(\".\")", "Color.RED", "cannot assign 'Color' to variable 'x' of type 'Fileset'", "enum Color {RED, BLUE}"),
            
            # enum vs enum
            ("Status.OK", "Color.RED", "cannot assign 'Color' to variable 'x' of type 'Status'", 
             "enum Status {OK, ERROR} enum Color {RED, BLUE}")
        ]

        for init_val, new_val, error_msg, preamble in test_cases:
            with self.subTest(init=init_val, new=new_val):
                code = f"""
                {preamble}
                main() {{
                    x = {init_val};
                    x = {new_val};
                }}
                """
                with self.assertRaises(SemanticError) as context:
                    self.run_script(code)
                self.assertIn(error_msg, str(context.exception))

    def test_type_mismatch_across_scopes(self):
        """
        Assigning a different type to an outer variable inside an inner block should fail.
        """

        code = """
        main() {
            a = 10;
            {
                a = "string";
            }
        }
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("Type mismatch: cannot assign 'string' to variable 'a' of type 'int'", str(context.exception))

    def test_undeclared_variable_usage(self):
        """
        Tests the attempt to use a variable that has not been initialized.
        """

        code = """
        main() {
            a = 5;
            b = a + undeclared_variable;
        }
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
            
        self.assertIn("Reference to an undeclared variable", str(context.exception))

    def test_compound_assignment_type_safety(self):
        """
        Tests if compound assignment operators also protect types 
        """

        code = """
        main() {
            x = 10;
            # int + float evaluates to float, so this operation should throw an error.
            x += 5.5; 
        }
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
            
        self.assertIn("Type mismatch: cannot assign 'float' to variable 'x' of type 'int'", str(context.exception))

    def test_enum_reassignment_success(self):
        """
        Tests that reassignment to the same enum type works.
        """
        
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

    def test_function_argument_type_mismatch(self):
        """Tests that function arguments are strictly typed."""
        
        code = """
        func(int x) int { 
            return x; 
        }
        main() { 
            func("string"); # Should fail because argument is expected to be int
        }
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("Type mismatch: expected 'int', got 'string'.", str(context.exception))

    def test_function_return_type_mismatch(self):
        """Tests that function return type is strictly checked."""
        
        code = """
        func() string { 
            return 10; 
        }
        main() { 
            func(); 
        }
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("Type mismatch: expected 'string', got 'int'.", str(context.exception))

    def test_explicit_cast_behavior(self):
        """Tests that explicit casting changes the type of the result."""
        code = """
        main() {
            x = 10;
            y = x as string;
            y = "hello";
            y = 20;
        }
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("cannot assign 'int' to variable 'y' of type 'string'", str(context.exception))

    def test_invalid_cast_throws_error(self):
        """Tests that illegal casting throws a runtime ValueError."""

        code = """
        main() {
            x = "abc" as int;
        }
        """
        with self.assertRaises(LoonRuntimeError) as context:
            self.run_script(code)
            
        loon_err = context.exception.loon_error
        self.assertEqual(loon_err.code.item_name, "ValueError")
        self.assertIn("Invalid format for int cast: 'abc'", loon_err.msg)

    def test_is_operator(self):
        """Tests the 'is' operator for type checking."""
        
        code = """
        main() {
            x = 10;
            if (x is int) {
                print("is_int");
            }
            if (x is string) {
                print("is_string");
            }
        }
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "is_int")

    def test_builtin_argument_type_enforcement(self):
        """Tests that built-in functions enforce correct argument types."""
        code = """
        main() {
            f = File(100);
        }
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("expected 'string', got 'int'", str(context.exception))

if __name__ == '__main__':
    unittest.main()
