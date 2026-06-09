import tempfile
import unittest
from pathlib import Path

from tests.integration_tests.base_test import BaseLoonTest
from interpreter.exceptions import SemanticError


class TestLoonWhile(BaseLoonTest):

    def test_while_basic_iteration(self):
        code = """
        main() {
            count = 0;
            while (count < 3) {
                count += 1;
            }
            print(count);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "3")

    def test_while_condition_false_never_executes(self):
        code = """
        main() {
            x = 0;
            while (false) {
                x = 99;
            }
            print(x);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "0")

    def test_while_implicit_bool_int(self):
        code = """
        main() {
            i = 2;
            while (i) {
                print("x");
                i -= 1;
            }
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "x\nx")

    def test_while_implicit_bool_fileset(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "f.txt").write_bytes(b"x")
            code = f"""
            main() {{
                fs = Fileset("{tmp}");
                while (fs) {{
                    print("yes");
                    break;
                }}
            }}
            """
            self.assertEqual(self.run_and_capture_output(code), "yes")

    def test_while_inner_scope_cleanup(self):
        code = """
        main() {
            i = 0;
            while (i < 1) {
                local_var = 99;
                i += 1;
            }
            print(local_var);
        }
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("undeclared variable: 'local_var'", str(context.exception))

    def test_break_exits_while(self):
        code = """
        main() {
            i = 0;
            while (i < 10) {
                i += 1;
                if (i == 3) {
                    break;
                }
            }
            print(i);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "3")

    def test_continue_skips_rest_of_body(self):
        code = """
        main() {
            i = 0;
            sum = 0;
            while (i < 3) {
                i += 1;
                if (i == 2) {
                    continue;
                }
                sum += i;
            }
            print(sum);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "4")


    def test_return_inside_while_exits_function(self):
        """return inside while loop propagates out of loop and function."""
        code = """
        first_over(int limit) int {
            i = 0;
            while (true) {
                i += 1;
                if (i > limit) { return i; }
            }
        }
        main() {
            print(first_over(3));
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "4")

    def test_break_only_exits_innermost_loop(self):
        """break inside nested while only breaks the inner loop."""
        code = """
        main() {
            i = 0;
            while (i < 3) {
                j = 0;
                while (j < 5) {
                    j += 1;
                    if (j == 2) { break; }
                }
                i += 1;
            }
            print(i);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "3")

    def test_continue_only_affects_innermost_loop(self):
        """continue inside nested while only skips the current inner iteration."""
        code = """
        main() {
            outer = 0;
            i = 0;
            while (i < 3) {
                i += 1;
                j = 0;
                while (j < 3) {
                    j += 1;
                    if (j == 2) { continue; }
                    outer += 1;
                }
            }
            print(outer);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "6")


if __name__ == '__main__':
    unittest.main()
