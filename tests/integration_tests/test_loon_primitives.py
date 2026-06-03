import tempfile
import unittest
from pathlib import Path
from interpreter.exceptions import SemanticError, LoonError
from tests.integration_tests.base_test import BaseLoonTest


class TestLoonPrimitives(BaseLoonTest):

    # =========================================================================
    # OVERFLOWS
    # =========================================================================

    def test_int_overflow_direct_arithmetic(self):
        """Int minimum value - 1 overflows."""
        code = """
        main() {
            x = -9223372036854775808;
            y = x - 1;
        }
        """
        with self.assertRaises(LoonError) as ctx:
            self.run_script(code)
        self.assertEqual(ctx.exception.code.item_name, "ArithmeticError")

    def test_int_overflow_negation_of_min(self):
        """Negation of int minimal value overflows."""
        code = """
        main() {
            x = -9223372036854775808;
            y = -x;
        }
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "ArithmeticError")

    def test_float_overflow(self):
        """Float arithmetic producing infinity raises ArithmeticError."""
        code = """
        main() {
            x = 99999.0;
            x = x * x;
            x = x * x;
            x = x * x;
            x = x * x;
            x = x * x;
            x = x * x;
        }
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "ArithmeticError")

    # =========================================================================
    # IMPLICIT CONVERTIONS
    # =========================================================================

    def test_implicit_int_float_promotion(self):
        """Int is implicitly promoted to float in mixed arithmetic expressions."""
        code = """
        main() {
            a = 3;
            b = 1.5;
            c = a + b;
            d = b * a;
            e = a - b;
            f = b / a;
            print(c, " ", c is float);
            print(d, " ", d is float);
            print(e, " ", e is float);
            print(f, " ", f is float);
        }
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "4.5 true\n4.5 true\n1.5 true\n0.5 true")

    def test_implicit_bool_from_int(self):
        """Int converts to bool: 0 is false, any other value is true."""
        code = """
        main() {
            if (0)  { print("0: true");  } else { print("0: false"); }
            if (1)  { print("1: true");  } else { print("1: false"); }
            if (-5) { print("-5: true"); } else { print("-5: false"); }
        }
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "0: false\n1: true\n-5: true")

    def test_implicit_bool_from_float(self):
        """Float converts to bool: 0.0 is false, any other value is true."""
        code = """
        main() {
            if (0.0)  { print("0.0: true");  } else { print("0.0: false"); }
            if (3.14) { print("3.14: true"); } else { print("3.14: false"); }
        }
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "0.0: false\n3.14: true")

    def test_implicit_bool_from_string(self):
        """String converts to bool: empty string is false, any other is true."""
        code = """
        main() {
            if ("")      { print("empty: true");    } else { print("empty: false"); }
            if ("hello") { print("nonempty: true"); } else { print("nonempty: false"); }
        }
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "empty: false\nnonempty: true")

    def test_implicit_bool_from_fileset(self):
        """Fileset converts to bool: empty set is false, non-empty is true."""
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "file.txt").write_text("x")
            code = f"""
            main() {{
                empty = Fileset("/nonexistent_path_xyz_123");
                nonempty = Fileset("{tmp}");
                if (empty)    {{ print("empty: true");    }} else {{ print("empty: false"); }}
                if (nonempty) {{ print("nonempty: true"); }} else {{ print("nonempty: false"); }}
            }}
            """
            output = self.run_and_capture_output(code)
        self.assertEqual(output, "empty: false\nnonempty: true")

    def test_implicit_bool_from_file(self):
        """File converts to bool: true if file exists on disk, false otherwise."""
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "test.txt"
            f.write_text("hello")
            code = f"""
            main() {{
                existing    = File("{f}");
                nonexistent = File("/nonexistent_path_xyz_123/file.txt");
                if (existing)    {{ print("existing:true");    }} else {{ print("existing:false"); }}
                if (nonexistent) {{ print("nonexistent:true"); }} else {{ print("nonexistent:false"); }}
            }}
            """
            output = self.run_and_capture_output(code)
        self.assertEqual(output, "existing:true\nnonexistent:false")

    def test_implicit_bool_from_directory(self):
        """Directory converts to bool: true if directory exists on disk, false otherwise."""
        with tempfile.TemporaryDirectory() as tmp:
            code = f"""
            main() {{
                existing    = Directory("{tmp}");
                nonexistent = Directory("/nonexistent_path_xyz_123");
                if (existing)    {{ print("existing: true");    }} else {{ print("existing: false"); }}
                if (nonexistent) {{ print("nonexistent: true"); }} else {{ print("nonexistent: false"); }}
            }}
            """
            output = self.run_and_capture_output(code)
        self.assertEqual(output, "existing: true\nnonexistent: false")

    def test_implicit_bool_from_enum_raises_error(self):
        """Enum values cannot be implicitly converted to bool."""
        code = """
        enum Status { OK, ERROR }
        main() {
            s = Status.OK;
            if (s) { print("true"); }
        }
        """
        with self.assertRaises(SemanticError):
            self.run_script(code)

    # =========================================================================
    # STRING ESCAPE SEQUENCES
    # =========================================================================

    def test_string_escape_sequences(self):
        """String supports escape sequences: \\n, \\t, \\", \\\\."""
        code = r"""
        main() {
            print("a\nb");
            print("a\tb");
            print("say \"hi\"");
            print("a\\b");
        }
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "a\nb\na\tb\nsay \"hi\"\na\\b")


if __name__ == '__main__':
    unittest.main()

