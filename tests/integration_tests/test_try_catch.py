import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tests.integration_tests.base_test import BaseLoonTest
from interpreter.exceptions import SemanticError, LoonError
from interpreter.loon_types import LoonFile


class TestErrorObject(BaseLoonTest):

    def test_error_msg_is_accessible(self):
        """err.msg returns a non-empty string describing the error."""
        code = """
        main() {
            try {
                x = 1 / 0;
            } catch (err) {
                print(err.msg);
            }
        }
        """
        result = self.run_and_capture_output(code)
        self.assertGreater(len(result), 0)

    def test_error_source_contains_line_number(self):
        """err.source contains the line number."""
        code = """
        main() {
            try {
                x = 1 / 0;
            } catch (err) {
                print(err.source);
            }
        }
        """
        result = self.run_and_capture_output(code)
        self.assertTrue(result.startswith("Line "))

    def test_error_code_cast_to_string(self):
        """err.code cast to string returns the error code name."""
        code = """
        main() {
            try {
                x = 1 / 0;
            } catch (err) {
                print(err.code as string);
            }
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "ArithmeticError")

    def test_error_code_cast_to_int(self):
        """err.code cast to int returns the numeric error code."""
        code = """
        main() {
            try {
                x = 1 / 0;
            } catch (err == ArithmeticError) {
                print(err.code as int);
            }
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "5")

    def test_error_code_comparison_with_enum_item(self):
        """err.code can be compared to a standard library error enum item."""
        code = """
        main() {
            try {
                x = 1 / 0;
            } catch (err == ArithmeticError) {
                if (err.code == ArithmeticError) { print("match"); }
            }
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "match")

    def test_error_compared_directly_to_enum_raises_semantic_error(self):
        """err == ErrorCode as an expression is not valid - only works as a catch filter."""
        code = """
        main() {
            try {
                x = 1 / 0;
            } catch (err) {
                print(err == ArithmeticError);
            }
        }
        """
        with self.assertRaises(SemanticError):
            self.run_script(code)

    def test_error_code_accessible_via_error_prefix(self):
        """Error codes are accessible both as Error.X and directly as X."""
        code = """
        main() {
            try {
                x = 1 / 0;
            } catch (err == ArithmeticError) {
                if (err.code == Error.ArithmeticError) { print("prefix match"); }
            }
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "prefix match")

    def test_all_error_codes_exist(self):
        """All built-in error codes are accessible as global constants."""
        code = """
        main() {
            print(ValueError as int);
            print(PermissionError as int);
            print(IOError as int);
            print(LimitExceeded as int);
            print(ArithmeticError as int);
            print(UnknownError as int);
        }
        """
        output = self.run_and_capture_output(code)
        lines = output.split('\n')
        self.assertEqual(len(lines), 6)
        self.assertTrue(all(line.isdigit() for line in lines))


class TestTryCatch(BaseLoonTest):

    def test_error_stops_try_block_execution(self):
        """Code after an error inside try is not executed."""
        code = """
        main() {
            result = "before";
            try {
                x = 1 / 0;
                result = "after_error";
            } catch (err) {}
            print(result);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "before")

    def test_catch_value_error(self):
        code = """
        main() {
            try {
                fs = Fileset(".", -5);
            } catch (err == ValueError) {
                print("caught");
            }
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "caught")

    def test_catch_arithmetic_error(self):
        code = """
        main() {
            try {
                x = 1 / 0;
            } catch (err == ArithmeticError) {
                print("caught");
            }
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "caught")

    def test_catch_limit_exceeded(self):
        code = """
        recurse() int {
            return recurse();
        }
        main() {
            try {
                recurse();
            } catch (err == LimitExceeded) {
                print("caught");
            }
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "caught")

    def test_catch_permission_error(self):
        import tempfile, os
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            locked = Path(tmp) / "locked_dir"
            locked.mkdir()
            (locked / "file.txt").write_bytes(b"x")
            os.chmod(locked, 0o444)
            try:
                code = f"""
                main() {{
                    try {{
                        File("{locked / 'file.txt'}").delete();
                    }} catch (err == PermissionError) {{
                        print("caught");
                    }}
                }}
                """
                self.assertEqual(self.run_and_capture_output(code), "caught")
            finally:
                os.chmod(locked, 0o755)

    def test_catch_unknown_error(self):
        with patch.object(LoonFile, 'delete', side_effect=RuntimeError("unexpected internal error")):
            code = """
            main() {
                try {
                    File("/any/path.txt").delete();
                } catch (err == UnknownError) {
                    print("caught");
                }
            }
            """
            self.assertEqual(self.run_and_capture_output(code), "caught")

    def test_catch_io_error(self):
        code = """
        main() {
            try {
                File("/nonexistent/path/ghost.txt").delete();
            } catch (err == IOError) {
                print("caught");
            }
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "caught")

    def test_specific_catch_does_not_match_wrong_error(self):
        """catch (err == IOError) does not catch ArithmeticError — error propagates."""
        code = """
        main() {
            try {
                x = 1 / 0;
            } catch (err == IOError) {
                print("wrong_catch");
            }
        }
        """
        with self.assertRaises(LoonError):
            self.run_script(code)

    def test_fallback_catch_catches_any_error(self):
        code = """
        main() {
            try {
                x = 1 / 0;
            } catch (error) {
                print("fallback");
            }
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "fallback")

    def test_multiple_catch_blocks_first_match_wins(self):
        """The first matching catch block executes; the rest are skipped."""
        code = """
        main() {
            try {
                x = "abc" as int;
            } catch (err == ArithmeticError) {
                print("arithmetic");
            } catch (err == ValueError) {
                print("value_error");
            } catch (err) {
                print("fallback");
            }
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "value_error")

    def test_duplicate_catch_error_codes_raises_semantic_error(self):
        """Two catch blocks for the same error code are not allowed."""
        code = """
        main() {
            try {
                x = 1 / 0;
            } catch (err == ArithmeticError) {
                print("first_catch");
            } catch (err == ArithmeticError) {
                print("second_catch");
            }
        }
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("ArithmeticError", str(context.exception))

    def test_fallback_catches_unmatched_error(self):
        """Fallback catch (err) catches an error when no filtered block matches."""
        code = """
        main() {
            try {
                x = 1 / 0;
            } catch (error == ValueError) {
                print("value_error");
            } catch (error) {
                print("fallback");
            }
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "fallback")

    def test_try_catch_does_not_catch_semantic_error(self):
        """Semantic error (e.g. undeclared variable) is not caught by try/catch."""
        code = """
        main() {
            try {
                x = undeclared;
            } catch (err) {
                print("caught");
            }
        }
        """
        with self.assertRaises(SemanticError):
            self.run_script(code)

    def test_nested_try_catch_inner_handles_own_error(self):
        """Inner try/catch handles its own error; outer catch is not triggered."""
        code = """
        main() {
            result = "start";
            try {
                try {
                    x = 1 / 0;
                } catch (err == ArithmeticError) {
                    result = result + "_inner";
                }
                result = result + "_after_inner";
            } catch (err) {
                result = result + "_outer";
            }
            print(result);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "start_inner_after_inner")

    def test_nested_try_catch_inner_rethrows_to_outer(self):
        """Error unhandled by inner catch propagates to outer catch."""
        code = """
        main() {
            try {
                try {
                    x = 1 / 0;
                } catch (err == ValueError) {
                    print("inner_wrong_catch");
                }
            } catch (err == ArithmeticError) {
                print("outer_caught");
            }
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "outer_caught")

    def test_mismatched_catch_variable_names_raises_semantic_error(self):
        """Different variable names in catch blocks of one try raises SemanticError."""
        code = """
        main() {
            try {
                x = 1 / 0;
            } catch (err == ArithmeticError) {
                print("1");
            } catch (other) {
                print("2");
            }
        }
        """
        with self.assertRaises(SemanticError):
            self.run_script(code)

    def test_fallback_catch_not_at_end_raises_semantic_error(self):
        """Fallback catch (err) before a filtered block raises SemanticError."""
        code = """
        main() {
            try {
                x = 1 / 0;
            } catch (err) {
                print("1");
            } catch (err == ArithmeticError) {
                print("2");
            }
        }
        """
        with self.assertRaises(SemanticError):
            self.run_script(code)

    def test_variable_declared_in_try_not_accessible_in_catch(self):
        """Variables declared inside try are scoped to the try block and not visible in catch."""
        code = """
        main() {
            try {
                declared_var = 42;
                x = 1 / 0;
            } catch (err) {
                print(declared_var);
            }
        }
        """
        with self.assertRaises(SemanticError) as ctx:
            self.run_script(code)
        self.assertIn("undeclared variable: 'declared_var'", str(ctx.exception))

    def test_catch_variable_not_accessible_outside_catch_block(self):
        """The catch variable is scoped to its catch block."""
        code = """
        main() {
            try {
                x = 1 / 0;
            } catch (err) {
                print("caught");
            }
            print(err);
        }
        """
        with self.assertRaises(SemanticError) as ctx:
            self.run_script(code)
        self.assertIn("undeclared variable: 'err'", str(ctx.exception))


if __name__ == '__main__':
    unittest.main()
