import unittest

from tests.integration_tests.base_test import BaseLoonTest
from interpreter.exceptions import SemanticError


class TestLoonIf(BaseLoonTest):

    def test_if_true_executes_body(self):
        code = """
        main() {
            if (true) {
                print("yes");
            }
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "yes")

    def test_if_false_skips_body(self):
        code = """
        main() {
            if (false) {
                print("yes");
            }
            print("after");
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "after")

    def test_if_else_true_branch(self):
        code = """
        main() {
            if (true) {
                print("if");
            } else {
                print("else");
            }
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "if")

    def test_if_else_false_branch(self):
        code = """
        main() {
            if (false) {
                print("if");
            } else {
                print("else");
            }
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "else")

    def test_if_elif_first_branch(self):
        code = """
        main() {
            x = 10;
            if (x > 5) {
                print("big");
            } elif (x > 0) {
                print("small");
            } else {
                print("zero");
            }
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "big")

    def test_if_elif_second_branch(self):
        code = """
        main() {
            x = 3;
            if (x > 5) {
                print("big");
            } elif (x > 0) {
                print("small");
            } else {
                print("zero");
            }
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "small")

    def test_if_elif_else_branch(self):
        code = """
        main() {
            x = 0;
            if (x > 5) {
                print("big");
            } elif (x > 0) {
                print("small");
            } else {
                print("zero");
            }
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "zero")

    def test_nested_if(self):
        code = """
        main() {
            x = 1;
            y = 2;
            if (x == 1) {
                if (y == 2) {
                    print("both");
                } else {
                    print("only x");
                }
            } else {
                print("neither");
            }
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "both")

    def test_nested_if_inner_false(self):
        code = """
        main() {
            x = 1;
            y = 99;
            if (x == 1) {
                if (y == 2) {
                    print("both");
                } else {
                    print("only x");
                }
            } else {
                print("neither");
            }
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "only x")

    # =========================== implicit bool in condition ===========================

    def test_if_implicit_bool_nonzero_int(self):
        code = """
        main() {
            if (42) { print("true"); } else { print("false"); }
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "true")

    def test_if_implicit_bool_zero_int(self):
        code = """
        main() {
            if (0) { print("true"); } else { print("false"); }
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "false")

    def test_if_implicit_bool_nonzero_float(self):
        code = """
        main() {
            if (3.14) { print("true"); } else { print("false"); }
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "true")

    def test_if_implicit_bool_zero_float(self):
        code = """
        main() {
            if (0.0) { print("true"); } else { print("false"); }
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "false")

    def test_if_implicit_bool_nonempty_string(self):
        code = """
        main() {
            if ("hello") { print("true"); } else { print("false"); }
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "true")

    def test_if_implicit_bool_empty_string(self):
        code = """
        main() {
            if ("") { print("true"); } else { print("false"); }
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "false")

    def test_if_implicit_bool_existing_file(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "f.txt"
            p.write_bytes(b"x")
            code = f"""
            main() {{
                f = File("{p}");
                if (f) {{ print("true"); }} else {{ print("false"); }}
            }}
            """
            self.assertEqual(self.run_and_capture_output(code), "true")

    def test_if_implicit_bool_nonexistent_file(self):
        code = """
        main() {
            f = File("/nonexistent/path/file.txt");
            if (f) { print("true"); } else { print("false"); }
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "false")

    def test_if_implicit_bool_existing_directory(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            code = f"""
            main() {{
                d = Directory("{tmp}");
                if (d) {{ print("true"); }} else {{ print("false"); }}
            }}
            """
            self.assertEqual(self.run_and_capture_output(code), "true")

    def test_if_implicit_bool_nonexistent_directory(self):
        code = """
        main() {
            d = Directory("/nonexistent/path/dir");
            if (d) { print("true"); } else { print("false"); }
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "false")

    def test_if_implicit_bool_nonempty_fileset(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "f.txt").write_bytes(b"x")
            code = f"""
            main() {{
                fs = Fileset("{tmp}");
                if (fs) {{ print("true"); }} else {{ print("false"); }}
            }}
            """
            self.assertEqual(self.run_and_capture_output(code), "true")

    def test_if_implicit_bool_empty_fileset(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            code = f"""
            main() {{
                fs = Fileset("{tmp}");
                if (fs) {{ print("true"); }} else {{ print("false"); }}
            }}
            """
            self.assertEqual(self.run_and_capture_output(code), "false")

    def test_if_enum_condition_raises_semantic_error(self):
        """Enum cannot be implicitly converted to bool."""
        code = """
        enum Color {RED=0}
        main() {
            if (Color.RED) { print("yes"); }
        }
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("Color", str(context.exception))
        self.assertIn("bool", str(context.exception))


if __name__ == '__main__':
    unittest.main()
