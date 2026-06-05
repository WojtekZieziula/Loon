import tempfile
import unittest
from pathlib import Path

from tests.integration_tests.base_test import BaseLoonTest
from interpreter.exceptions import SemanticError, LoonError
from parser.parser import ParseError


class TestArithmeticOperations(BaseLoonTest):

    # --- int op int -> int ---

    def test_int_arithmetic_addition(self):
        """int + int returns int."""
        code = """
        main() {
            x = 10 + 3;
            print(x, " ", x is int);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "13 true")

    def test_int_arithmetic_subtraction(self):
        """int - int returns int."""
        code = """
        main() {
            x = 10 - 3;
            print(x, " ", x is int);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "7 true")

    def test_int_arithmetic_multiplication(self):
        """int * int returns int."""
        code = """
        main() {
            x = 10 * 3;
            print(x, " ", x is int);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "30 true")

    def test_int_arithmetic_division(self):
        """int / int returns int (truncated)."""
        code = """
        main() {
            x = 10 / 3;
            print(x, " ", x is int);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "3 true")

    # --- float op float -> float ---

    def test_float_arithmetic_addition(self):
        """float + float returns float."""
        code = """
        main() {
            x = 1.5 + 2.5;
            print(x, " ", x is float);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "4.0 true")

    def test_float_arithmetic_subtraction(self):
        """float - float returns float."""
        code = """
        main() {
            x = 5.0 - 1.5;
            print(x, " ", x is float);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "3.5 true")

    def test_float_arithmetic_multiplication(self):
        """float * float returns float."""
        code = """
        main() {
            x = 2.0 * 3.0;
            print(x, " ", x is float);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "6.0 true")

    def test_float_arithmetic_division(self):
        """float / float returns float."""
        code = """
        main() {
            x = 7.0 / 2.0;
            print(x, " ", x is float);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "3.5 true")

    # --- int op float -> float ---

    def test_int_plus_float_promotes_to_float(self):
        """int + float returns float."""
        code = """
        main() {
            x = 3 + 1.5;
            print(x, " ", x is float);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "4.5 true")

    def test_int_minus_float_promotes_to_float(self):
        """int - float returns float."""
        code = """
        main() {
            x = 5 - 1.5;
            print(x, " ", x is float);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "3.5 true")

    def test_int_times_float_promotes_to_float(self):
        """int * float returns float."""
        code = """
        main() {
            x = 3 * 2.0;
            print(x, " ", x is float);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "6.0 true")

    def test_int_div_float_promotes_to_float(self):
        """int / float returns float."""
        code = """
        main() {
            x = 5 / 2.0;
            print(x, " ", x is float);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "2.5 true")

    # --- float op int -> float ---

    def test_float_plus_int_promotes_to_float(self):
        """float + int returns float."""
        code = """
        main() {
            x = 1.5 + 3;
            print(x, " ", x is float);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "4.5 true")

    def test_float_minus_int_promotes_to_float(self):
        """float - int returns float."""
        code = """
        main() {
            x = 5.0 - 2;
            print(x, " ", x is float);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "3.0 true")

    def test_float_times_int_promotes_to_float(self):
        """float * int returns float."""
        code = """
        main() {
            x = 2.5 * 2;
            print(x, " ", x is float);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "5.0 true")

    def test_float_div_int_promotes_to_float(self):
        """float / int returns float."""
        code = """
        main() {
            x = 5.0 / 2;
            print(x, " ", x is float);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "2.5 true")


class TestDivisionByZero(BaseLoonTest):

    def test_int_division_by_zero_raises_arithmetic_error(self):
        """int / 0 raises ArithmeticError."""
        code = """
        main() {
            x = 10 / 0;
        }
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "ArithmeticError")

    def test_float_division_by_zero_raises_arithmetic_error(self):
        """float / 0.0 raises ArithmeticError."""
        code = """
        main() {
            x = 10.0 / 0.0;
        }
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "ArithmeticError")

    def test_int_div_float_zero_raises_arithmetic_error(self):
        """int / 0.0 raises ArithmeticError."""
        code = """
        main() {
            x = 10 / 0.0;
        }
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "ArithmeticError")

    def test_float_div_int_zero_raises_arithmetic_error(self):
        """float / 0 raises ArithmeticError."""
        code = """
        main() {
            x = 10.0 / 0;
        }
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "ArithmeticError")


class TestComparisonOperations(BaseLoonTest):

    # --- int op int -> bool ---

    def test_int_comparison_operators(self):
        """All comparison operators work correctly for int op int."""
        code = """
        main() {
            a = 5;
            b = 3;
            print(a < b);
            print(a > b);
            print(a <= b);
            print(a >= b);
            print(a == b);
            print(a != b);
        }
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "false\ntrue\nfalse\ntrue\nfalse\ntrue")

    # --- float op float -> bool ---

    def test_float_comparison_operators(self):
        """All comparison operators work correctly for float op float."""
        code = """
        main() {
            a = 2.5;
            b = 2.5;
            print(a < b);
            print(a > b);
            print(a <= b);
            print(a >= b);
            print(a == b);
            print(a != b);
        }
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "false\nfalse\ntrue\ntrue\ntrue\nfalse")

    # --- int op float -> bool ---

    def test_int_float_comparison_operators(self):
        """All comparison operators work for int op float (int promoted)."""
        code = """
        main() {
            a = 3;
            b = 3.0;
            print(a < b);
            print(a > b);
            print(a <= b);
            print(a >= b);
            print(a == b);
            print(a != b);
        }
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "false\nfalse\ntrue\ntrue\ntrue\nfalse")

    # --- float op int -> bool ---

    def test_float_int_comparison_operators(self):
        """All comparison operators work for float op int (int promoted)."""
        code = """
        main() {
            a = 4.0;
            b = 5;
            print(a < b);
            print(a > b);
            print(a <= b);
            print(a >= b);
            print(a == b);
            print(a != b);
        }
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "true\nfalse\ntrue\nfalse\nfalse\ntrue")


class TestIsOperator(BaseLoonTest):

    def test_is_operator_primitive_types(self):
        """is operator correctly identifies primitive types."""
        code = """
        main() {
            i = 42;
            f = 3.14;
            b = true;
            s = "hello";
            print(i is int);
            print(f is float);
            print(b is bool);
            print(s is string);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "true\ntrue\ntrue\ntrue")

    def test_is_operator_complex_types(self):
        """is operator correctly identifies File, Directory and Fileset."""
        code = """
        main() {
            f = File("/tmp/test.txt");
            d = Directory("/tmp");
            fs = Fileset("/tmp");
            print(f is File);
            print(d is Directory);
            print(fs is Fileset);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "true\ntrue\ntrue")

    def test_is_operator_enum_type(self):
        """is operator correctly identifies enum types."""
        code = """
        enum Color { RED, GREEN }
        main() {
            c = Color.RED;
            print(c is Color);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "true")

    def test_is_operator_returns_false_for_wrong_type(self):
        """is operator returns false when type does not match."""
        code = """
        main() {
            x = 42;
            print(x is float);
            print(x is string);
            print(x is bool);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "false\nfalse\nfalse")

    def test_is_operator_cross_complex_types(self):
        """is operator returns false for wrong complex type."""
        code = """
        main() {
            f = File("/tmp/test.txt");
            print(f is Directory);
            print(f is Fileset);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "false\nfalse")

    def test_is_operator_wrong_enum_type(self):
        """is operator returns false for wrong enum type."""
        code = """
        enum Color { RED, GREEN }
        enum Status { OK, ERROR }
        main() {
            c = Color.RED;
            print(c is Color);
            print(c is Status);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "true\nfalse")
        
class TestLogicalOperations(BaseLoonTest):

    # --- and ---

    def test_and_truth_table(self):
        """and returns correct results for all bool combinations."""
        code = """
        main() {
            print(true and true);
            print(true and false);
            print(false and true);
            print(false and false);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "true\nfalse\nfalse\nfalse")

    def test_or_truth_table(self):
        """or returns correct results for all bool combinations."""
        code = """
        main() {
            print(true or true);
            print(true or false);
            print(false or true);
            print(false or false);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "true\ntrue\ntrue\nfalse")

    def test_and_with_implicit_bool_conversion(self):
        """and implicitly converts operands to bool."""
        code = """
        main() {
            print(1 and "hello");
            print(0 and "hello");
            print(1 and "");
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "true\nfalse\nfalse")

    def test_or_with_implicit_bool_conversion(self):
        """or implicitly converts operands to bool."""
        code = """
        main() {
            print(0 or "hello");
            print(0 or "");
            print(1 or "");
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "true\nfalse\ntrue")

    def test_and_short_circuit(self):
        """and does not evaluate right side when left is false."""
        code = """
        main() {
            x = 0;
            if (false and x / 0 == 0) {
                print("zero-division");
            } else {
                print("short-circuit");
            }
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "short-circuit")

    def test_or_short_circuit(self):
        """or does not evaluate right side when left is true."""
        code = """
        main() {
            if (true or 1 / 0 == 0) {
                print("short-circuit");
            }
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "short-circuit")

    def test_and_or_with_complex_types(self):
        """File, Directory and Fileset can be used as and/or operands via implicit bool."""
        code = """
        main() {
            existing_dir = Directory("/tmp");
            ghost_file = File("/nonexistent_xyz_123/file.txt");
            empty_fs = Fileset("/nonexistent_xyz_123");
            print(existing_dir and true);
            print(ghost_file and true);
            print(true or empty_fs);
            print(empty_fs or true);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "true\nfalse\ntrue\ntrue")

    def test_enum_as_and_operand_raises_semantic_error(self):
        """Enum cannot be implicitly converted to bool for and/or operators."""
        code = """
        enum Status { OK }
        main() {
            s = Status.OK;
            if (s and true) { print("ok"); }
        }
        """
        with self.assertRaises(SemanticError):
            self.run_script(code)

    def test_enum_as_or_operand_raises_semantic_error(self):
        """Enum cannot be implicitly converted to bool for or operator."""
        code = """
        enum Status { OK }
        main() {
            s = Status.OK;
            if (false or s) { print("ok"); }
        }
        """
        with self.assertRaises(SemanticError):
            self.run_script(code)


class TestStringOperations(BaseLoonTest):

    def test_string_concatenation(self):
        """string + string returns concatenated string."""
        code = """
        main() {
            s = "hello" + " " + "world";
            print(s, " ", s is string);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "hello world true")

    def test_string_concatenation_with_empty(self):
        """Concatenating with empty string returns original string."""
        code = """
        main() {
            s = "hello" + "";
            print(s);
            s2 = "" + "world";
            print(s2);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "hello\nworld")

    def test_string_equality(self):
        """string == string returns true for identical strings."""
        code = """
        main() {
            print("abc" == "abc");
            print("abc" == "ABC");
            print("abc" != "abc");
            print("abc" != "xyz");
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "true\nfalse\nfalse\ntrue")


class TestEnumOperations(BaseLoonTest):

    def test_enum_equality_same_item(self):
        """== returns true for the same enum item."""
        code = """
        enum Status { OK, ERROR }
        main() {
            a = Status.OK;
            b = Status.OK;
            print(a == b);
            print(a != b);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "true\nfalse")

    def test_enum_equality_different_items(self):
        """== returns false for different items of the same enum."""
        code = """
        enum Status { OK, ERROR }
        main() {
            print(Status.OK == Status.ERROR);
            print(Status.OK != Status.ERROR);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "false\ntrue")

    def test_enum_comparison_different_types_raises_semantic_error(self):
        """Comparing enum items from different enum types raises SemanticError."""
        code = """
        enum Status { OK }
        enum State { OK }
        main() {
            x = Status.OK == State.OK;
        }
        """
        with self.assertRaises(SemanticError):
            self.run_script(code)


class TestFileEqualityOperations(BaseLoonTest):

    def test_file_equality_same_path(self):
        """File == File returns true for identical paths."""
        code = """
        main() {
            f1 = File("/tmp/test.txt");
            f2 = File("/tmp/test.txt");
            print(f1 == f2);
            print(f1 != f2);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "true\nfalse")

    def test_file_equality_different_paths(self):
        """File == File returns false for different paths."""
        code = """
        main() {
            f1 = File("/tmp/a.txt");
            f2 = File("/tmp/b.txt");
            print(f1 == f2);
            print(f1 != f2);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "false\ntrue")


class TestDirectoryEqualityOperations(BaseLoonTest):

    def test_directory_equality_same_path(self):
        """Directory == Directory returns true for identical paths."""
        code = """
        main() {
            d1 = Directory("/tmp");
            d2 = Directory("/tmp");
            print(d1 == d2);
            print(d1 != d2);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "true\nfalse")

    def test_directory_equality_different_paths(self):
        """Directory == Directory returns false for different paths."""
        code = """
        main() {
            d1 = Directory("/tmp/a");
            d2 = Directory("/tmp/b");
            print(d1 == d2);
            print(d1 != d2);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "false\ntrue")


class TestFilesetEqualityOperations(BaseLoonTest):

    def setUp(self):
        self.test_dir = tempfile.TemporaryDirectory()
        self.base = Path(self.test_dir.name)
        self.base_str = str(self.base)
        (self.base / "file1.txt").write_bytes(b"x")
        (self.base / "file2.txt").write_bytes(b"x")

    def tearDown(self):
        self.test_dir.cleanup()

    def test_fileset_equality_same_elements(self):
        """Fileset == Fileset returns true when both scan the same directory."""
        code = f"""
        main() {{
            fs1 = Fileset("{self.base_str}");
            fs2 = Fileset("{self.base_str}");
            print(fs1 == fs2);
            print(fs1 != fs2);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "true\nfalse")

    def test_fileset_equality_different_elements(self):
        """Fileset == Fileset returns false when elements differ."""
        code = f"""
        main() {{
            fs_all = Fileset("{self.base_str}");
            fs_one = fs_all.take_first(1);
            print(fs_all == fs_one);
            print(fs_all != fs_one);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "false\ntrue")

    def test_fileset_equality_order_independent(self):
        """Fileset == Fileset is true regardless of iteration order."""
        code = f"""
        main() {{
            fs1 = Fileset("{self.base_str}");
            fs2 = Fileset("{self.base_str}").order_descending($.path);
            print(fs1 == fs2);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "true")

    def test_empty_fileset_equals_empty_fileset_same_path(self):
        """Two empty Filesets from the same path are equal."""
        code = f"""
        main() {{
            empty1 = Fileset("{self.base_str}").where($.path != $.path);
            empty2 = Fileset("{self.base_str}").where($.path != $.path);
            print(empty1 == empty2);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "true")

    def test_empty_fileset_equals_empty_fileset_different_paths(self):
        """Two empty Filesets from different paths are equal."""
        with tempfile.TemporaryDirectory() as other_dir:
            code = f"""
            main() {{
                empty1 = Fileset("{self.base_str}").where($.path != $.path);
                empty2 = Fileset("{other_dir}");
                print(empty1 == empty2);
            }}
            """
            self.assertEqual(self.run_and_capture_output(code), "true")


class TestFilesetSetOperations(BaseLoonTest):

    def setUp(self):
        self.test_dir = tempfile.TemporaryDirectory()
        self.base = Path(self.test_dir.name)
        self.base_str = str(self.base)
        (self.base / "file1.txt").write_bytes(b"x")
        (self.base / "file2.txt").write_bytes(b"x")
        (self.base / "subdir").mkdir()

    def tearDown(self):
        self.test_dir.cleanup()

    # --- Fileset + Fileset ---

    def test_fileset_union_partial_overlap(self):
        """Fileset + Fileset with partial overlap returns union of all unique elements."""
        # base has: file1.txt, file2.txt, subdir
        # take_first(2) = {file1.txt, file2.txt}, take_last(2) = {file2.txt, subdir}
        # union = {file1.txt, file2.txt, subdir} = 3 elements
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}");
            left  = fs.take_first(2);
            right = fs.take_last(2);
            result = left + right;
            print(result.count);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "3")

    def test_fileset_union_disjoint(self):
        """Fileset + Fileset of disjoint sets contains all elements from both and returns Fileset."""
        # filter_files gives {file1, file2}; filter_dirs gives {subdir}
        code = f"""
        main() {{
            files = Fileset("{self.base_str}").filter_files();
            dirs  = Fileset("{self.base_str}").filter_dirs();
            result = files + dirs;
            print(result.count);
            print(result is Fileset);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "3\ntrue")

    def test_fileset_union_right_subset_of_left(self):
        """Fileset + Fileset returns same-content result when right is subset of left."""
        code = f"""
        main() {{
            all = Fileset("{self.base_str}");
            subset = all.take_first(1);
            result = all + subset;
            print(result.count);
            print(result == all);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "3\ntrue")

    def test_fileset_union_left_subset_of_right(self):
        """Fileset + Fileset returns same-content result as right when left is subset of right."""
        code = f"""
        main() {{
            all = Fileset("{self.base_str}");
            subset = all.take_first(1);
            result = subset + all;
            print(result.count);
            print(result == all);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "3\ntrue")

    def test_fileset_union_empty_left_returns_right(self):
        """empty Fileset + Fileset returns same-content result as right."""
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}");
            empty = fs.where($.path != $.path);
            result = empty + fs;
            print(result.count);
            print(result == fs);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "3\ntrue")

    def test_fileset_union_empty_right_returns_left(self):
        """Fileset + empty Fileset returns same count."""
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            empty = Fileset("{self.base_str}").filter_files().where($.path != $.path);
            result = fs + empty;
            print(result.count);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "2")

    # --- Fileset - Fileset ---

    def test_fileset_difference_removes_common(self):
        """Fileset - Fileset removes elements present in both and returns Fileset."""
        code = f"""
        main() {{
            all = Fileset("{self.base_str}").filter_files();
            one = all.take_first(1);
            result = all - one;
            print(result.count);
            print(result is Fileset);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "1\ntrue")

    def test_fileset_difference_disjoint_sets(self):
        """Fileset - Fileset returns same-content result when sets are disjoint."""
        code = f"""
        main() {{
            files = Fileset("{self.base_str}").filter_files();
            dirs  = Fileset("{self.base_str}").filter_dirs();
            result = files - dirs;
            print(result.count);
            print(result == files);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "2\ntrue")

    def test_fileset_minus_empty_fileset(self):
        """Fileset - empty Fileset returns same count."""
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            empty = fs.where($.path != $.path);
            result = fs - empty;
            print(result.count);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "2")

    # --- Fileset + File ---

    def test_fileset_plus_file_adds_new_element(self):
        """Fileset + File adds a new file to the set and returns Fileset."""
        ghost = str(self.base / "ghost.txt")
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            result = fs + File("{ghost}");
            print(result.count);
            print(result is Fileset);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "3\ntrue")

    def test_fileset_plus_file_already_present(self):
        """Fileset + File that is already in the set does not change count."""
        existing = str(self.base / "file1.txt")
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            result = fs + File("{existing}");
            print(result.count);
            print(result == fs);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "2\ntrue")

    # --- Fileset + Directory ---

    def test_fileset_plus_directory_adds_new_element(self):
        """Fileset + Directory adds a new directory to the set."""
        subdir = str(self.base / "subdir")
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            result = fs + Directory("{subdir}");
            print(result.count);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "3")

    def test_fileset_plus_directory_already_present(self):
        """Fileset + Directory that is already in the set does not change count."""
        subdir = str(self.base / "subdir")
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}");
            result = fs + Directory("{subdir}");
            print(result.count);
            print(result == fs);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "3\ntrue")

    # --- Fileset - File ---

    def test_fileset_minus_file_removes_element(self):
        """Fileset - File removes the given file from the set and returns Fileset."""
        file1 = str(self.base / "file1.txt")
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            result = fs - File("{file1}");
            print(result.count);
            print(result is Fileset);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "1\ntrue")

    def test_fileset_minus_file_not_present(self):
        """Fileset - File that is not in the set returns same-content result."""
        ghost = str(self.base / "ghost.txt")
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            result = fs - File("{ghost}");
            print(result.count);
            print(result == fs);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "2\ntrue")

    # --- Fileset - Directory ---

    def test_fileset_minus_directory_removes_element(self):
        """Fileset - Directory removes the given directory from the set."""
        subdir = str(self.base / "subdir")
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}");
            result = fs - Directory("{subdir}");
            print(result.count);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "2")

    def test_fileset_minus_directory_not_present(self):
        """Fileset - Directory not in set returns same-content result."""
        subdir = str(self.base / "subdir")
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            result = fs - Directory("{subdir}");
            print(result.count);
            print(result == fs);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "2\ntrue")

    # --- File + Fileset ---

    def test_file_plus_fileset_adds_new_element(self):
        """File + Fileset adds the file to the set and returns Fileset."""
        ghost = str(self.base / "ghost.txt")
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            result = File("{ghost}") + fs;
            print(result.count);
            print(result is Fileset);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "3\ntrue")

    def test_file_plus_fileset_already_present(self):
        """File + Fileset where file is already in set returns same-content result."""
        existing = str(self.base / "file1.txt")
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            result = File("{existing}") + fs;
            print(result.count);
            print(result == fs);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "2\ntrue")

    # --- Directory + Fileset ---

    def test_directory_plus_fileset_adds_new_element(self):
        """Directory + Fileset adds the directory to the set."""
        subdir = str(self.base / "subdir")
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            result = Directory("{subdir}") + fs;
            print(result.count);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "3")

    def test_directory_plus_fileset_already_present(self):
        """Directory + Fileset where directory is already in set returns same-content result."""
        subdir = str(self.base / "subdir")
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}");
            result = Directory("{subdir}") + fs;
            print(result.count);
            print(result == fs);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "3\ntrue")


class TestCompoundAssignmentPrimitivesOperations(BaseLoonTest):

    def test_int_add_assign(self):
        """x += y is equivalent to x = x + y for int."""
        code = """
        main() {
            x = 10;
            x += 5;
            print(x, " ", x is int);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "15 true")

    def test_int_subtract_assign(self):
        """x -= y is equivalent to x = x - y for int."""
        code = """
        main() {
            x = 10;
            x -= 3;
            print(x);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "7")

    def test_int_multiply_assign(self):
        """x *= y is equivalent to x = x * y for int."""
        code = """
        main() {
            x = 4;
            x *= 3;
            print(x);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "12")

    def test_int_divide_assign(self):
        """x /= y is equivalent to x = x / y for int."""
        code = """
        main() {
            x = 10;
            x /= 3;
            print(x, " ", x is int);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "3 true")

    def test_float_add_assign(self):
        """x += y works for float."""
        code = """
        main() {
            x = 1.5;
            x += 2.5;
            print(x);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "4.0")

    def test_float_subtract_assign(self):
        """x -= y works for float."""
        code = """
        main() {
            x = 5.0;
            x -= 1.5;
            print(x);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "3.5")

    def test_float_multiply_assign(self):
        """x *= y works for float."""
        code = """
        main() {
            x = 2.0;
            x *= 3.0;
            print(x);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "6.0")

    def test_float_divide_assign(self):
        """x /= y works for float."""
        code = """
        main() {
            x = 7.0;
            x /= 2.0;
            print(x);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "3.5")

    def test_string_add_assign(self):
        """x += y concatenates strings."""
        code = """
        main() {
            s = "hello";
            s += " world";
            print(s);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "hello world")

    def test_compound_assign_type_mismatch_raises_error(self):
        """int += float raises SemanticError due to type mismatch."""
        code = """
        main() {
            x = 10;
            x += 1.5;
        }
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("cannot assign 'float' to variable 'x' of type 'int'", str(context.exception))

    def test_compound_assign_on_undeclared_variable_raises_error(self):
        """x += 5 where x is undeclared raises SemanticError."""
        code = """
        main() {
            x += 5;
        }
        """
        with self.assertRaises(SemanticError):
            self.run_script(code)


class TestFilesetCompoundAssignmentOperations(BaseLoonTest):

    def setUp(self):
        self.test_dir = tempfile.TemporaryDirectory()
        self.base = Path(self.test_dir.name)
        self.base_str = str(self.base)
        (self.base / "file1.txt").write_bytes(b"x")
        (self.base / "file2.txt").write_bytes(b"x")
        (self.base / "subdir").mkdir()

    def tearDown(self):
        self.test_dir.cleanup()

    def test_fileset_add_assign_fileset(self):
        """fs += other_fs adds all elements from other_fs."""
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            dirs = Fileset("{self.base_str}").filter_dirs();
            fs += dirs;
            print(fs.count);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "3")

    def test_fileset_subtract_assign_fileset(self):
        """fs -= other_fs removes elements present in other_fs."""
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            one = fs.take_first(1);
            fs -= one;
            print(fs.count);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "1")

    def test_fileset_add_assign_file(self):
        """fs += File adds a new file to the set."""
        ghost = str(self.base / "ghost.txt")
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            fs += File("{ghost}");
            print(fs.count);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "3")

    def test_fileset_add_assign_directory(self):
        """fs += Directory adds a new directory to the set."""
        subdir = str(self.base / "subdir")
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            fs += Directory("{subdir}");
            print(fs.count);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "3")

    def test_fileset_subtract_assign_file(self):
        """fs -= File removes a file from the set."""
        file1 = str(self.base / "file1.txt")
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            fs -= File("{file1}");
            print(fs.count);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "1")

    def test_fileset_subtract_assign_directory(self):
        """fs -= Directory removes a directory from the set."""
        subdir = str(self.base / "subdir")
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}");
            fs -= Directory("{subdir}");
            print(fs.count);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "2")

    def test_fileset_multiply_assign_raises_semantic_error(self):
        """fs *= anything raises SemanticError (no * operator for Fileset)."""
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}");
            fs *= 2;
        }}
        """
        with self.assertRaises(SemanticError):
            self.run_script(code)

    def test_fileset_divide_assign_raises_semantic_error(self):
        """fs /= anything raises SemanticError (no / operator for Fileset)."""
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}");
            fs /= 2;
        }}
        """
        with self.assertRaises(SemanticError):
            self.run_script(code)

    def test_fileset_add_assign_incompatible_type_raises_semantic_error(self):
        """fs += int raises SemanticError."""
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}");
            fs += 1;
        }}
        """
        with self.assertRaises(SemanticError):
            self.run_script(code)

    def test_fileset_subtract_assign_incompatible_type_raises_semantic_error(self):
        """fs -= string raises SemanticError."""
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}");
            fs -= "file1.txt";
        }}
        """
        with self.assertRaises(SemanticError):
            self.run_script(code)


class TestInvalidTypeOperations(BaseLoonTest):
    """Unsupported operator/type combinations raise SemanticError."""

    def _expect_semantic_error(self, expr: str, preamble: str = ""):
        code = f"""
        {preamble}
        main() {{
            x = {expr};
        }}
        """
        with self.assertRaises(SemanticError):
            self.run_script(code)

    def test_int_plus_string_raises_error(self):
        self._expect_semantic_error("1 + \"a\"")

    def test_int_plus_bool_raises_error(self):
        self._expect_semantic_error("1 + true")

    def test_int_plus_file_raises_error(self):
        self._expect_semantic_error("1 + File(\"/tmp/x\")")

    def test_string_minus_string_raises_error(self):
        self._expect_semantic_error("\"a\" - \"b\"")

    def test_string_multiply_raises_error(self):
        self._expect_semantic_error("\"a\" * 2")

    def test_string_divide_raises_error(self):
        self._expect_semantic_error("\"a\" / 2")

    def test_file_plus_file_raises_error(self):
        self._expect_semantic_error("File(\"/a\") + File(\"/b\")")

    def test_file_plus_int_raises_error(self):
        self._expect_semantic_error("File(\"/a\") + 1")

    def test_directory_plus_directory_raises_error(self):
        self._expect_semantic_error("Directory(\"/a\") + Directory(\"/b\")")

    def test_directory_minus_fileset_raises_error(self):
        self._expect_semantic_error("Directory(\"/a\") - Fileset(\"/a\")")

    def test_string_greater_than_raises_error(self):
        self._expect_semantic_error("\"a\" > \"b\"")

    def test_string_less_than_raises_error(self):
        self._expect_semantic_error("\"a\" < \"b\"")

    def test_file_greater_than_raises_error(self):
        self._expect_semantic_error("File(\"/a\") > File(\"/b\")")

    def test_bool_less_than_raises_error(self):
        self._expect_semantic_error("true < false")

    def test_fileset_greater_than_raises_error(self):
        self._expect_semantic_error("Fileset(\"/a\") > Fileset(\"/b\")")

    def test_int_equals_string_raises_error(self):
        self._expect_semantic_error("1 == \"1\"")

    def test_file_equals_directory_raises_error(self):
        self._expect_semantic_error("File(\"/a\") == Directory(\"/a\")")

    def test_int_equals_file_raises_error(self):
        self._expect_semantic_error("1 == File(\"/a\")")

    def test_enum_equals_int_raises_error(self):
        self._expect_semantic_error("Status.OK == 1", preamble="enum Status { OK }")


class TestUnaryOperators(BaseLoonTest):

    def setUp(self):
        self.test_dir = tempfile.TemporaryDirectory()
        self.base = Path(self.test_dir.name)
        self.base_str = str(self.base)
        (self.base / "file.txt").write_bytes(b"x")
        (self.base / "subdir").mkdir()

    def tearDown(self):
        self.test_dir.cleanup()

    # --- ! (logical not) ---

    def test_not_true(self):
        code = "main() { print(!true); }"
        self.assertEqual(self.run_and_capture_output(code), "false")

    def test_not_false(self):
        code = "main() { print(!false); }"
        self.assertEqual(self.run_and_capture_output(code), "true")

    def test_not_nonzero_int(self):
        code = "main() { print(!1); }"
        self.assertEqual(self.run_and_capture_output(code), "false")

    def test_not_zero_int(self):
        code = "main() { print(!0); }"
        self.assertEqual(self.run_and_capture_output(code), "true")

    def test_not_nonzero_float(self):
        code = "main() { print(!1.5); }"
        self.assertEqual(self.run_and_capture_output(code), "false")

    def test_not_zero_float(self):
        code = "main() { print(!0.0); }"
        self.assertEqual(self.run_and_capture_output(code), "true")

    def test_not_nonempty_string(self):
        code = 'main() { print(!"hello"); }'
        self.assertEqual(self.run_and_capture_output(code), "false")

    def test_not_empty_string(self):
        code = 'main() { print(!""); }'
        self.assertEqual(self.run_and_capture_output(code), "true")

    def test_not_existing_file_returns_false(self):
        existing = str(self.base / "file.txt")
        code = f'main() {{ print(!File("{existing}")); }}'
        self.assertEqual(self.run_and_capture_output(code), "false")

    def test_not_nonexistent_file_returns_true(self):
        ghost = str(self.base / "ghost.txt")
        code = f'main() {{ print(!File("{ghost}")); }}'
        self.assertEqual(self.run_and_capture_output(code), "true")

    def test_not_existing_directory_returns_false(self):
        subdir = str(self.base / "subdir")
        code = f'main() {{ print(!Directory("{subdir}")); }}'
        self.assertEqual(self.run_and_capture_output(code), "false")

    def test_not_nonexistent_directory_returns_true(self):
        ghost = str(self.base / "ghost_dir")
        code = f'main() {{ print(!Directory("{ghost}")); }}'
        self.assertEqual(self.run_and_capture_output(code), "true")

    def test_not_nonempty_fileset_returns_false(self):
        code = f'main() {{ print(!Fileset("{self.base_str}")); }}'
        self.assertEqual(self.run_and_capture_output(code), "false")

    def test_not_empty_fileset_returns_true(self):
        code = f"""
        main() {{
            empty = Fileset("{self.base_str}").where($.path != $.path);
            print(!empty);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "true")

    def test_not_result_is_bool(self):
        code = "main() { x = !0; print(x is bool); }"
        self.assertEqual(self.run_and_capture_output(code), "true")

    def test_not_enum_raises_semantic_error(self):
        code = """
        enum Status { OK }
        main() {
            s = Status.OK;
            x = !s;
        }
        """
        with self.assertRaises(SemanticError):
            self.run_script(code)

    def test_not_error_raises_semantic_error(self):
        code = """
        main() {
            try { x = 1/0; }
            catch (e == ArithmeticError) { y = !e; }
        }
        """
        with self.assertRaises(SemanticError):
            self.run_script(code)

    # --- - (arithmetic negation) ---

    def test_negate_int(self):
        code = "main() { print(-5); }"
        self.assertEqual(self.run_and_capture_output(code), "-5")

    def test_negate_float(self):
        code = "main() { print(-3.5); }"
        self.assertEqual(self.run_and_capture_output(code), "-3.5")

    def test_negate_preserves_type_int(self):
        code = "main() { x = -4; print(x is int); }"
        self.assertEqual(self.run_and_capture_output(code), "true")

    def test_negate_preserves_type_float(self):
        code = "main() { x = -1.5; print(x is float); }"
        self.assertEqual(self.run_and_capture_output(code), "true")

    def test_double_negate_int(self):
        code = "main() { print(-(-5)); }"
        self.assertEqual(self.run_and_capture_output(code), "5")

    def test_negate_string_raises_semantic_error(self):
        code = 'main() { x = -"hello"; }'
        with self.assertRaises(SemanticError):
            self.run_script(code)

    def test_negate_bool_raises_semantic_error(self):
        code = "main() { x = -true; }"
        with self.assertRaises(SemanticError):
            self.run_script(code)

    def test_negate_file_raises_semantic_error(self):
        code = 'main() { x = -File("/a"); }'
        with self.assertRaises(SemanticError):
            self.run_script(code)


class TestOperatorPrecedenceAndAssociativity(BaseLoonTest):

    def test_multiplication_before_addition(self):
        """* binds tighter than +: 2 + 3 * 4 = 14."""
        code = "main() { print(2 + 3 * 4); }"
        self.assertEqual(self.run_and_capture_output(code), "14")

    def test_division_before_subtraction(self):
        """/ binds tighter than -: 10 - 6 / 2 = 7."""
        code = "main() { print(10 - 6 / 2); }"
        self.assertEqual(self.run_and_capture_output(code), "7")

    def test_addition_before_comparison(self):
        """+ binds tighter than <: 1 + 2 < 3 + 2 → 3 < 5 = true."""
        code = "main() { print(1 + 2 < 3 + 2); }"
        self.assertEqual(self.run_and_capture_output(code), "true")

    def test_comparison_before_and(self):
        """< binds tighter than and: 1 < 2 and 3 < 4 = true."""
        code = "main() { print(1 < 2 and 3 < 4); }"
        self.assertEqual(self.run_and_capture_output(code), "true")

    def test_and_before_or(self):
        """and binds tighter than or: true or false and false = true."""
        code = "main() { print(true or false and false); }"
        self.assertEqual(self.run_and_capture_output(code), "true")

    def test_not_before_and(self):
        """! binds tighter than and: !false and false = (true) and false = false."""
        code = "main() { print(!false and false); }"
        self.assertEqual(self.run_and_capture_output(code), "false")

    def test_unary_minus_before_addition(self):
        """Unary - binds tighter than +: -2 + 5 = 3."""
        code = "main() { print(-2 + 5); }"
        self.assertEqual(self.run_and_capture_output(code), "3")

    def test_as_before_addition(self):
        """as binds tighter than +: \"3\" as int + 2 = (\"3\" as int) + 2 = 5."""
        code = 'main() { print("3" as int + 2); }'
        self.assertEqual(self.run_and_capture_output(code), "5")

    def test_subtraction_is_left_associative(self):
        """10 - 4 - 2 = (10 - 4) - 2 = 4, not 10 - (4 - 2) = 8."""
        code = "main() { print(10 - 4 - 2); }"
        self.assertEqual(self.run_and_capture_output(code), "4")

    def test_division_is_left_associative(self):
        """8 / 2 / 2 = (8 / 2) / 2 = 2, not 8 / (2 / 2) = 8."""
        code = "main() { print(8 / 2 / 2); }"
        self.assertEqual(self.run_and_capture_output(code), "2")

    def test_string_concatenation_is_left_associative(self):
        """"a" + "b" + "c" = ("a" + "b") + "c" = "abc"."""
        code = 'main() { print("a" + "b" + "c"); }'
        self.assertEqual(self.run_and_capture_output(code), "abc")

    def test_parentheses_override_mul_precedence(self):
        """(2 + 3) * 4 = 20, not 2 + (3 * 4) = 14."""
        code = "main() { print((2 + 3) * 4); }"
        self.assertEqual(self.run_and_capture_output(code), "20")

    def test_double_not_with_parentheses(self):
        """!(!true) works with parentheses and returns true (double negation)."""
        code = "main() { print(!(!true)); }"
        self.assertEqual(self.run_and_capture_output(code), "true")

    def test_parenthesized_comparison_used_as_comparison_operand_raises_semantic_error(self):
        """(a < b) < c parses OK but raises SemanticError at runtime (bool < bool)."""
        code = """
        main() {
            a = 1; b = 2; c = 3;
            x = (a < b) < c;
        }
        """
        with self.assertRaises(SemanticError):
            self.run_script(code)

    def test_chained_less_than_is_parse_error(self):
        """a < b < c raises ParseError."""
        code = """
        main() {
            a = 1; b = 2; c = 3;
            x = a < b < c;
        }
        """
        with self.assertRaises(ParseError):
            self.run_script(code)

    def test_double_not_without_parentheses_is_parse_error(self):
        """!!true raises ParseError."""
        code = "main() { x = !!true; }"
        with self.assertRaises(ParseError):
            self.run_script(code)

    def test_chained_assignment_is_parse_error(self):
        """a = b = 5 raises ParseError."""
        code = """
        main() {
            a = 1; b = 1;
            a = b = 5;
        }
        """
        with self.assertRaises(ParseError):
            self.run_script(code)

    def test_chained_equality_is_parse_error(self):
        """1 == 2 == 3 raises ParseError."""
        code = "main() { x = 1 == 2 == 3; }"
        with self.assertRaises(ParseError):
            self.run_script(code)


class TestExplicitCast(BaseLoonTest):

    def setUp(self):
        self.test_dir = tempfile.TemporaryDirectory()
        self.base = Path(self.test_dir.name)
        self.base_str = str(self.base)
        (self.base / "file.txt").write_bytes(b"x")
        (self.base / "subdir").mkdir()

    def tearDown(self):
        self.test_dir.cleanup()

    # --- as string ---

    def test_int_as_string(self):
        code = "main() { print(42 as string); }"
        self.assertEqual(self.run_and_capture_output(code), "42")

    def test_float_as_string(self):
        code = "main() { print(3.5 as string); }"
        self.assertEqual(self.run_and_capture_output(code), "3.5")

    def test_bool_as_string(self):
        code = 'main() { print(true as string, " ", false as string); }'
        self.assertEqual(self.run_and_capture_output(code), "true false")

    def test_enum_as_string_returns_item_name(self):
        code = """
        enum Level { CRITICAL, WARNING }
        main() { print(Level.CRITICAL as string); }
        """
        self.assertEqual(self.run_and_capture_output(code), "CRITICAL")

    # --- as int ---

    def test_float_as_int_truncates(self):
        code = 'main() { print(3.9 as int, " ", -3.9 as int); }'
        self.assertEqual(self.run_and_capture_output(code), "3 -3")

    def test_string_as_int(self):
        code = 'main() { print("42" as int); }'
        self.assertEqual(self.run_and_capture_output(code), "42")

    def test_string_as_int_invalid_raises_value_error(self):
        code = 'main() { x = "abc" as int; }'
        with self.assertRaises(LoonError) as ctx:
            self.run_script(code)
        self.assertEqual(ctx.exception.code.item_name, "ValueError")

    def test_enum_as_int_returns_internal_value(self):
        code = "main() { print(IOError as int); }"
        self.assertEqual(self.run_and_capture_output(code), "3")

    # --- as float ---

    def test_int_as_float(self):
        code = 'main() { x = 3 as float; print(x, " ", x is float); }'
        self.assertEqual(self.run_and_capture_output(code), "3.0 true")

    def test_string_as_float(self):
        code = 'main() { print("3.14" as float); }'
        self.assertEqual(self.run_and_capture_output(code), "3.14")

    def test_string_as_float_invalid_raises_value_error(self):
        code = 'main() { x = "abc" as float; }'
        with self.assertRaises(LoonError) as ctx:
            self.run_script(code)
        self.assertEqual(ctx.exception.code.item_name, "ValueError")

    # --- as bool ---

    def test_int_as_bool(self):
        code = 'main() { print(0 as bool, " ", 1 as bool); }'
        self.assertEqual(self.run_and_capture_output(code), "false true")

    def test_float_as_bool(self):
        code = 'main() { print(0.0 as bool, " ", 1.5 as bool); }'
        self.assertEqual(self.run_and_capture_output(code), "false true")

    def test_string_as_bool(self):
        code = 'main() { print("" as bool, " ", "hi" as bool); }'
        self.assertEqual(self.run_and_capture_output(code), "false true")

    def test_existing_file_as_bool(self):
        existing = str(self.base / "file.txt")
        code = f'main() {{ print(File("{existing}") as bool); }}'
        self.assertEqual(self.run_and_capture_output(code), "true")

    def test_nonexistent_file_as_bool(self):
        ghost = str(self.base / "ghost.txt")
        code = f'main() {{ print(File("{ghost}") as bool); }}'
        self.assertEqual(self.run_and_capture_output(code), "false")

    def test_existing_directory_as_bool(self):
        subdir = str(self.base / "subdir")
        code = f'main() {{ print(Directory("{subdir}") as bool); }}'
        self.assertEqual(self.run_and_capture_output(code), "true")

    def test_nonexistent_directory_as_bool(self):
        ghost = str(self.base / "ghost_dir")
        code = f'main() {{ print(Directory("{ghost}") as bool); }}'
        self.assertEqual(self.run_and_capture_output(code), "false")

    def test_nonempty_fileset_as_bool(self):
        code = f'main() {{ print(Fileset("{self.base_str}") as bool); }}'
        self.assertEqual(self.run_and_capture_output(code), "true")

    def test_empty_fileset_as_bool(self):
        code = f"""
        main() {{
            empty = Fileset("{self.base_str}").where($.path != $.path);
            print(empty as bool);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "false")

    # --- identity casts ---

    def test_identity_cast_primitives(self):
        """Casting a primitive to its own type is always legal and returns the same value."""
        code = """
        main() {
            print(42 as int);
            print(3.14 as float);
            print(true as bool);
            print("hello" as string);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "42\n3.14\ntrue\nhello")

    def test_identity_cast_enum(self):
        """Casting an enum value to its own enum type is legal."""
        code = """
        enum Color { RED, BLUE }
        main() {
            c = Color.RED as Color;
            print(c);
        }
        """
        self.assertEqual(self.run_and_capture_output(code), "RED")

    def test_identity_cast_file(self):
        """Casting a File to File type is legal."""
        path = str(self.base / "file.txt")
        code = f"""
        main() {{
            f = File("{path}") as File;
            print(f is File);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "true")

    def test_identity_cast_directory(self):
        """Casting a Directory to Directory type is legal."""
        path = str(self.base / "subdir")
        code = f"""
        main() {{
            d = Directory("{path}") as Directory;
            print(d is Directory);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "true")

    def test_identity_cast_fileset(self):
        """Casting a Fileset to Fileset type is legal."""
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}") as Fileset;
            print(fs is Fileset);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "true")

    # --- invalid casts ---

    def test_bool_as_int_raises_semantic_error(self):
        code = "main() { x = true as int; }"
        with self.assertRaises(SemanticError):
            self.run_script(code)

    def test_bool_as_float_raises_semantic_error(self):
        code = "main() { x = false as float; }"
        with self.assertRaises(SemanticError):
            self.run_script(code)

    def test_file_as_int_raises_semantic_error(self):
        code = 'main() { x = File("/a") as int; }'
        with self.assertRaises(SemanticError):
            self.run_script(code)

    def test_file_as_string_raises_semantic_error(self):
        code = 'main() { x = File("/a") as string; }'
        with self.assertRaises(SemanticError):
            self.run_script(code)

    def test_fileset_as_string_raises_semantic_error(self):
        code = f'main() {{ x = Fileset("{self.base_str}") as string; }}'
        with self.assertRaises(SemanticError):
            self.run_script(code)

    def test_directory_as_float_raises_semantic_error(self):
        code = 'main() { x = Directory("/a") as float; }'
        with self.assertRaises(SemanticError):
            self.run_script(code)

    def test_enum_as_bool_raises_semantic_error(self):
        code = """
        enum Status { OK }
        main() { x = Status.OK as bool; }
        """
        with self.assertRaises(SemanticError):
            self.run_script(code)

    def test_enum_as_float_raises_semantic_error(self):
        code = """
        enum Status { OK }
        main() { x = Status.OK as float; }
        """
        with self.assertRaises(SemanticError):
            self.run_script(code)

    def test_error_as_int_raises_semantic_error(self):
        code = """
        main() {
            try { x = 1/0; } catch (err) {
                y = err as int;
            }
        }
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("Error", str(context.exception))
        self.assertIn("int", str(context.exception))

    def test_error_as_string_raises_semantic_error(self):
        code = """
        main() {
            try { x = 1/0; } catch (err) {
                y = err as string;
            }
        }
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("Error", str(context.exception))
        self.assertIn("string", str(context.exception))


if __name__ == '__main__':
    unittest.main()
