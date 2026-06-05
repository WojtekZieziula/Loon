import unittest
from parser.parser import ParseError
from interpreter.exceptions import SemanticError, LoonError
from tests.integration_tests.base_test import BaseLoonTest
from config import InterpreterConfig


class TestLoonCore(BaseLoonTest):
    """
    Tests that verify key Loon's concepts.
    """

    # =========================================================================
    # VARIABLES
    # =========================================================================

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

    def test_type_freezing(self):
        """Data type is once set and cannot be changed"""
        code = """
        main() {
            x = 10;
            y = x as string;
            x = y;
        }
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("cannot assign 'string' to variable 'x' of type 'int'", str(context.exception))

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

    def test_variable_declaration_without_initialization_is_rejected(self):
        """Loon doesn't allow variable declaration without initialization."""
        code = """
        main() {
            int x;
        }
        """
        with self.assertRaises(ParseError):
            self.run_script(code)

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

    # =========================================================================
    # PROGRAM STRUCTURE
    # =========================================================================    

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
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("undeclared variable: 'y'", str(context.exception))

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

    def test_type_mismatch_across_scopes(self):
        """Assigning a different type to an outer variable inside an inner block should fail."""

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

    def test_break_outside_loop_raises_error(self):
        code = """
        main() {
            break;
        }
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("'break' statement must be inside a loop", str(context.exception))

    def test_continue_outside_loop_raises_error(self):
        code = """
        main() {
            continue;
        }
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("'continue' statement must be inside a loop", str(context.exception))

    # =========================================================================
    # IDENTIFIERS
    # =========================================================================  

    def test_identifiers_are_case_sensitive(self):
        """variable, Variable and VARIABLE are three independent identifiers."""
        code = """
        main() {
            variable = 1;
            Variable = 2;
            VARIABLE = 3;
            print(variable, " ", Variable, " ", VARIABLE);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "1 2 3")

    def test_builtin_identifier_assignment_raises_semantic_error(self):
        """Assigning to any built-in identifier raises SemanticError."""
        protected_names = [
            "int", "float", "bool", "string",
            "print", "input",
            "File", "Directory", "Fileset",
            "Error",
            "ValueError", "PermissionError", "IOError",
            "LimitExceeded", "ArithmeticError", "UnknownError",
        ]
        for name in protected_names:
            with self.subTest(name=name):
                code = f"""
                main() {{
                    {name} = 10;
                }}
                """
                with self.assertRaises(SemanticError) as context:
                    self.run_script(code)
                self.assertIn("built-in identifier", str(context.exception))

    def test_function_name_cannot_be_used_as_variable(self):
        """A user-defined function name cannot be used as a variable."""
        code = """
        helper() { }
        main() {
            helper = 10;
        }
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("function or enum", str(context.exception))

    def test_enum_name_cannot_be_used_as_variable(self):
        """A user-defined enum name cannot be used as a variable."""
        code = """
        enum Color { RED, GREEN }
        main() {
            Color = 10;
        }
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("function or enum", str(context.exception))

    def test_true_false_cannot_be_assigned(self):
        """true and false cannot be used as assignment targets."""
        for expr in ["true = false;", "false = true;"]:
            with self.subTest(expr=expr):
                code = f"main() {{ {expr} }}"
                with self.assertRaises(SemanticError):
                    self.run_script(code)

    def test_dollar_cannot_be_assigned(self):
        """$ cannot be used as an assignment target."""
        code = """
        main() {
            $ = 5;
        }
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("built-in identifier", str(context.exception))

    def test_dollar_outside_dollar_expression_raises_semantic_error(self):
        code = f"""
        main() {{
            x = $;
        }}
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("dollar expression", str(context.exception))

    def test_dollar_property_outside_dollar_expression_raises_semantic_error(self):
        code = f"""
        main() {{
            x = $.size;
        }}
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("dollar expression", str(context.exception))

    def test_enum_named_as_existing_function_raises_parse_error(self):
        """Defining an enum with the same name as an existing function raises ParseError."""
        code = """
        helper() { }
        enum helper { A, B }
        main() { }
        """
        with self.assertRaises(ParseError):
            self.run_script(code)

    def test_function_named_as_existing_enum_raises_parse_error(self):
        """Defining a function with the same name as an existing enum raises ParseError."""
        code = """
        enum Color { RED, GREEN }
        Color() { }
        main() { }
        """
        with self.assertRaises(ParseError):
            self.run_script(code)

    # =========================================================================
    # FUNCTIONS
    # =========================================================================  

    def test_function_returns_correct_value(self):
        """A typed function returns the declared type with correct value."""
        code = """
        add(int a, int b) int {
            return a + b;
        }
        main() {
            print(add(3, 4));
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "7")

    def test_void_function_without_return(self):
        """A void function can complete without a return statement."""
        code = """
        greet(string name) {
            print("hello ", name);
        }
        main() {
            greet("world");
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "hello world")

    def test_void_function_with_early_return(self):
        """A void function can use empty return; to exit early."""
        code = """
        maybe_print(bool flag) {
            if (!flag) {
                return;
            }
            print("printed");
        }
        main() {
            maybe_print(false);
            maybe_print(true);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "printed")

    def test_empty_return_in_typed_function_raises_semantic_error(self):
        """return; in a function that declares a return type raises SemanticError."""
        code = """
        func() int {
            return;
        }
        main() { func(); }
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("Missing return value: expected 'int'.", str(context.exception))

    def test_missing_return_in_typed_function_raises_semantic_error(self):
        """A typed function that never executes return raises SemanticError."""
        code = """
        func() int {
            x = 1;
        }
        main() { func(); }
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("Function 'func' must return a value of type 'int'.", str(context.exception))

    def test_return_value_from_void_function_raises_semantic_error(self):
        """return value; in a void function raises SemanticError."""
        code = """
        func() {
            return 42;
        }
        main() { func(); }
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("Cannot return a value from a void function.", str(context.exception))

    def test_missing_arguments_raises_semantic_error(self):
        """Calling a function with missing arguments raises SemanticError."""
        code = """
        add(int a, int b) int { return a + b; }
        main() { add(1); }
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("missing required argument 'b'", str(context.exception))

    def test_too_many_arguments_raises_semantic_error(self):
        """Calling a function with too many arguments raises SemanticError."""
        code = """
        add(int a, int b) int { return a + b; }
        main() { add(1, 2, 3); }
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("expects 2 argument(s), got 3", str(context.exception))

    def test_function_argument_type_mismatch(self):
        """Tests that function arguments are strictly typed."""
        
        code = """
        func(int x) int { 
            return x; 
        }
        main() { 
            func("string");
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

    def test_argument_modification_does_not_affect_caller(self):
        """Reassigning a parameter inside a function does not affect the caller's variable."""
        code = """
        increment(int x) {
            x = x + 1;
        }
        main() {
            a = 10;
            increment(a);
            print(a);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "10")

    # =========================================================================
    # DEFAULT PARAMETERS
    # =========================================================================

    def test_default_parameter_used_when_omitted(self):
        """Omitted argument uses the declared default value."""
        code = """
        greet(string name, string greeting = "hello") {
            print(greeting, " ", name);
        }
        main() {
            greet("world");
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "hello world")

    def test_default_parameter_overridden_when_provided(self):
        """Explicitly provided argument overrides the default value."""
        code = """
        greet(string name, string greeting = "hello") {
            print(greeting, " ", name);
        }
        main() {
            greet("world", "hi");
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "hi world")

    def test_multiple_default_parameters(self):
        """Multiple default parameters can be omitted partially or fully."""
        code = """
        func(int a, int b = 10, int c = 20) int {
            return a + b + c;
        }
        main() {
            print(func(1));
            print(func(1, 2));
            print(func(1, 2, 3));
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "31\n23\n6")

    def test_wrong_type_for_optional_parameter_raises_semantic_error(self):
        """Passing wrong type for an optional parameter raises SemanticError."""
        code = """
        func(int a, bool flag = true) { }
        main() { func(1, 42); }
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("expected 'bool', got 'int'", str(context.exception))

    def test_required_parameter_after_optional_raises_parse_error(self):
        """A required parameter placed after an optional one raises ParseError."""
        code = """
        func(int a, int b = 10, int c) { }
        main() { }
        """
        with self.assertRaises(ParseError) as context:
            self.run_script(code)
        self.assertIn("Required parameter 'c' cannot follow an optional parameter", str(context.exception))

    # =========================================================================
    # RECURSION
    # =========================================================================

    def test_recursion_works(self):
        """A recursive function computes the correct result."""
        code = """
        factorial(int n) int {
            if (n <= 1) {
                return 1;
            }
            return n * factorial(n - 1);
        }
        main() {
            print(factorial(5));
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "120")

    def test_infinite_recursion_raises_limit_exceeded(self):
        """Unbounded recursion raises LimitExceeded runtime error."""
        code = """
        inf() { inf(); }
        main() { inf(); }
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "LimitExceeded")

    def test_recursion_limit_is_exact(self):
        """Exactly max_recursion_depth calls succeed; one more raises LimitExceeded.
        """
        original = InterpreterConfig.max_recursion_depth
        InterpreterConfig.max_recursion_depth = 100
        try:
            code_func = """
            countdown(int n) {{
                if (n == 1) {{ return; }}
                countdown(n - 1);
            }}
            main() {{ countdown({n}); }}
            """
            self.run_script(code_func.format(n=99))

            with self.assertRaises(LoonError) as context:
                self.run_script(code_func.format(n=100))
            self.assertEqual(context.exception.code.item_name, "LimitExceeded")
        finally:
            InterpreterConfig.max_recursion_depth = original

    # # ===================================================================================

    # def test_builtin_argument_type_enforcement(self):
    #     """Tests that built-in functions enforce correct argument types."""
    #     code = """
    #     main() {
    #         f = File(100);
    #     }
    #     """
    #     with self.assertRaises(SemanticError) as context:
    #         self.run_script(code)
    #     self.assertIn("expected 'string', got 'int'", str(context.exception))
    

    # # ===================================================================================


if __name__ == '__main__':
    unittest.main()
