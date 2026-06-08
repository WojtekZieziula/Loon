import tempfile
import unittest
from pathlib import Path

from tests.integration_tests.test_loon_fs import _BaseLoonFSTest
from tests.integration_tests.base_test import BaseLoonTest
from interpreter.exceptions import LoonError, SemanticError


class TestLoonFilesetProperties(_BaseLoonFSTest):

    def test_fileset_alphabetical_ordering(self):
        """Tests if Fileset stores and iterates elements in alphabetical order (based on path)."""

        code = f"""
        main() {{
            fs = Fileset("{self.base_str}", -1);

            foreach item in fs {{
                print(item.path);
            }}
        }}
        """
        output = self.run_and_capture_output(code)

        expected_order = sorted([
            str(self.file1.resolve()),
            str(self.base_path.resolve() / "symlink.txt"),
            str(self.subdir.resolve()),
            str(self.file2.resolve()),
            str(self.subsubdir.resolve()),
            str(self.file3.resolve())
        ])

        expected_output = "\n".join(expected_order)
        self.assertEqual(output, expected_output)

    def test_fileset_keeps_symlinks_as_separate_elements(self):
        """Tests that a symlink is kept in the Fileset as its own element rather than being merged with its target."""

        code = f"""
        main() {{
            # file1.txt, symlink.txt and subdir - 3 distinct entries at depth 0
            fs = Fileset("{self.base_str}", 0);
            print(fs.count);
        }}
        """
        output = self.run_and_capture_output(code).strip()
        self.assertEqual(output, "3")

    def test_fileset_attributes(self):
        """Tests .count, .size, and .allocated_size attributes."""
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}", -1);
            print(fs.count, "|", fs.size, "|", fs.allocated_size >= fs.size);
        }}
        """
        output = self.run_and_capture_output(code).strip()
        self.assertEqual(output, "6|37|true")

    def test_fileset_empty_on_invalid_paths(self):
        """
        Tests whether scanning is resolved correctly if folder doesn't exist
        or there's a file with the same name as our scanned folder.
        """

        code = f"""
        main() {{
            fs_ghost = Fileset("{self.base_str}/nowhere");
            fs_file = Fileset("{self.base_str}/file1.txt");

            print(fs_ghost.count, " ", fs_file.count);
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "0 0")

    def test_fileset_default_and_zero_depth(self):
        """Tests default scanning depth."""

        code = f"""
        main() {{
            fs_default = Fileset("{self.base_str}");
            fs_zero = Fileset("{self.base_str}", 0);

            print(fs_default.count, "|", fs_zero.count);
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "3|3")

    def test_fileset_positive_depth(self):
        """Tests positive scanning depth."""

        code = f"""
        main() {{
            fs_depth_1 = Fileset("{self.base_str}", 1);
            print(fs_depth_1.count);
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "5")

    def test_fileset_infinite_depth(self):
        """Tests scanning with no depth limit."""

        code = f"""
        main() {{
            fs_infinite = Fileset("{self.base_str}", -1);
            print(fs_infinite.count);
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "6")

    def test_fileset_max_depth_validation(self):
        """Tests invalid depth limit."""
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}", -5);
        }}
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)

        self.assertEqual(context.exception.code.item_name, "ValueError")
        self.assertIn("cannot be less than -1", context.exception.msg)

    def test_symlink_loop_does_not_cause_infinite_recursion(self):
        """Fileset scan with max_depth=-1 terminates correctly even with a symlink loop."""
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "file.txt").write_bytes(b"x")
            subdir = base / "subdir"
            subdir.mkdir()
            (subdir / "file2.txt").write_bytes(b"y")
            (subdir / "loop").symlink_to(base)

            code = f"""
            main() {{
                fs = Fileset("{base}", -1);
                print(fs.count);
            }}
            """
            output = self.run_and_capture_output(code)
            self.assertEqual(int(output), 4)

class TestLoonFilesetMethods(BaseLoonTest):

    def setUp(self):
        self.test_dir = tempfile.TemporaryDirectory()
        self.base_path = Path(self.test_dir.name)
        self.base_str = str(self.base_path)

        # Files: a.txt (10 bytes), b.log (5 bytes), c.txt (20 bytes)
        # Dirs:  dir_x, dir_y
        (self.base_path / "a.txt").write_bytes(b"0123456789")
        (self.base_path / "b.log").write_bytes(b"01234")
        (self.base_path / "c.txt").write_bytes(b"01234567890123456789")
        (self.base_path / "dir_x").mkdir()
        (self.base_path / "dir_y").mkdir()

    def tearDown(self):
        self.test_dir.cleanup()

    # =========================== filter_dirs ===========================

    def test_filter_dirs_returns_only_directories(self):
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}");
            dirs = fs.filter_dirs();
            print(dirs.count);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "2")

    def test_filter_dirs_on_files_only_fileset_returns_empty(self):
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            dirs = fs.filter_dirs();
            print(dirs.count);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "0")

    def test_filter_dirs_on_empty_fileset_returns_empty(self):
        empty_dir = self.base_path / "empty"
        empty_dir.mkdir()
        code = f"""
        main() {{
            fs = Fileset("{empty_dir}");
            dirs = fs.filter_dirs();
            print(dirs.count);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "0")

    def test_filter_dirs_does_not_modify_original(self):
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}");
            original_count = fs.count;
            dirs = fs.filter_dirs();
            print(original_count);
            print(fs.count);
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "5\n5")

    # =========================== filter_files ===========================

    def test_filter_files_returns_only_files(self):
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}");
            files = fs.filter_files();
            print(files.count);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "3")

    def test_filter_files_on_dirs_only_fileset_returns_empty(self):
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_dirs();
            files = fs.filter_files();
            print(files.count);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "0")

    def test_filter_files_on_empty_fileset_returns_empty(self):
        empty_dir = self.base_path / "empty"
        empty_dir.mkdir()
        code = f"""
        main() {{
            fs = Fileset("{empty_dir}");
            files = fs.filter_files();
            print(files.count);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "0")

    def test_filter_files_does_not_modify_original(self):
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}");
            original_count = fs.count;
            files = fs.filter_files();
            print(original_count);
            print(fs.count);
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "5\n5")

    # =========================== where ===========================

    def test_where_filters_by_extension(self):
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            txt = fs.where($.ext == ".txt");
            print(txt.count);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "2")

    def test_where_with_always_true_condition_keeps_all(self):
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            all = fs.where($.size >= 0);
            print(all.count);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "3")

    def test_where_with_always_false_condition_returns_empty(self):
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            none = fs.where($.size < 0);
            print(none.count);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "0")

    def test_where_truthy_string_keeps_all_files_with_extension(self):
        """Non-empty string is truthy, so all files with extensions pass."""
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            result = fs.where($.ext);
            print(result.count);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "3")

    def test_where_does_not_modify_original(self):
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            filtered = fs.where($.ext == ".txt");
            print(fs.count);
            print(filtered.count);
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "3\n2")

    def test_where_on_empty_fileset_returns_empty(self):
        empty_dir = self.base_path / "empty"
        empty_dir.mkdir()
        code = f"""
        main() {{
            fs = Fileset("{empty_dir}");
            result = fs.where($.size > 0);
            print(result.count);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "0")

    def test_where_with_constant_false_returns_empty(self):
        """Plain expression without $ is valid - evaluated to the same value for each element."""
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            result = fs.where(false);
            print(result.count);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "0")

    def test_where_with_enum_raises_semantic_error(self):
        """Enum values cannot be implicitly converted to bool — where must reject them."""
        code = f"""
        enum Color {{RED=0}}
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            fs.where(Color.RED);
        }}
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("Color", str(context.exception))
        self.assertIn("bool", str(context.exception))

    # =========================== order_ascending ===========================

    def test_order_ascending_by_size(self):
        """After ordering, first() should be the smallest file."""
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            sorted = fs.order_ascending($.size);
            print(sorted.first().name);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "b")

    def test_order_ascending_by_name(self):
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            sorted = fs.order_ascending($.name);
            print(sorted.first().name);
            print(sorted.last().name);
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "a\nc")

    def test_order_ascending_preserves_order_for_subsequent_operations(self):
        """take_first after order_ascending should respect the sort order."""
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            top2 = fs.order_ascending($.size).take_first(2);
            print(top2.first().name);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "b")

    def test_order_ascending_does_not_modify_original(self):
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            sorted = fs.order_ascending($.size);
            print(fs.count);
            print(sorted.count);
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "3\n3")

    def test_order_ascending_boolean_key_raises_semantic_error(self):
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            fs.order_ascending($.size > 5);
        }}
        """
        with self.assertRaises(SemanticError) as ctx:
            self.run_script(code)
        self.assertIn("bool", str(ctx.exception))
        self.assertIn("int", str(ctx.exception))

    def test_order_ascending_fileset_key_raises_semantic_error(self):
        """Sorting by a complex type is not allowed."""
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            fs.order_ascending(Fileset("{self.base_str}"));
        }}
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("Fileset", str(context.exception))
        self.assertIn("int", str(context.exception))

    def test_order_ascending_by_float_key(self):
        """Sorting by a float expression is allowed."""
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            sorted = fs.order_ascending($.size as float);
            print(sorted.first().name);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "b")

    def test_order_ascending_with_constant_expression(self):
        """Constant expression without $ is valid - all elements get the same key."""
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            sorted = fs.order_ascending(1);
            print(sorted.count);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "3")

    # =========================== order_descending ===========================

    def test_order_descending_by_size(self):
        """After ordering descending, first() should be the largest file."""
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            sorted = fs.order_descending($.size);
            print(sorted.first().name);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "c")

    def test_order_descending_preserves_order_for_subsequent_operations(self):
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            bottom2 = fs.order_descending($.size).take_last(2);
            print(bottom2.last().name);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "b")

    def test_order_descending_does_not_modify_original(self):
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            sorted = fs.order_descending($.size);
            print(fs.count);
            print(sorted.count);
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "3\n3")

    def test_order_descending_by_name(self):
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            sorted = fs.order_descending($.name);
            print(sorted.first().name);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "c")

    def test_order_descending_by_float_key(self):
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            sorted = fs.order_descending($.size as float);
            print(sorted.first().name);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "c")

    def test_order_descending_with_constant_expression(self):
        """Constant expression without $ is valid - all elements get the same key."""
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            sorted = fs.order_descending(1);
            print(sorted.count);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "3")

    def test_order_descending_boolean_key_raises_semantic_error(self):
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            fs.order_descending(true);
        }}
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("bool", str(context.exception))
        self.assertIn("int", str(context.exception))

    def test_order_descending_file_key_raises_semantic_error(self):
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            f = File("{self.base_str}/a.txt");
            fs.order_descending(f);
        }}
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("File", str(context.exception))
        self.assertIn("int", str(context.exception))

    # =========================== first / last ===========================

    def test_first_returns_first_element_alphabetically(self):
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            print(fs.first().name);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "a")

    def test_first_on_empty_fileset_raises_value_error(self):
        empty_dir = self.base_path / "empty"
        empty_dir.mkdir()
        code = f"""
        main() {{
            fs = Fileset("{empty_dir}");
            fs.first();
        }}
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "ValueError")

    def test_last_returns_last_element_alphabetically(self):
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            print(fs.last().name);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "c")

    def test_last_on_empty_fileset_raises_value_error(self):
        empty_dir = self.base_path / "empty"
        empty_dir.mkdir()
        code = f"""
        main() {{
            fs = Fileset("{empty_dir}");
            fs.last();
        }}
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "ValueError")

    # =========================== take_first ===========================

    def test_take_first_standard_case(self):
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            result = fs.take_first(2);
            print(result.count);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "2")

    def test_take_first_returns_first_n_in_order(self):
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            result = fs.order_ascending($.size).take_first(2);
            print(result.first().name);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "b")

    def test_take_first_count_exceeds_size_returns_all(self):
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            result = fs.take_first(100);
            print(result.count);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "3")

    def test_take_first_zero_returns_empty(self):
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            result = fs.take_first(0);
            print(result.count);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "0")

    def test_take_first_negative_count_raises_runtime_error(self):
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            fs.take_first(-1);
        }}
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "ValueError")

    # =========================== take_last ===========================

    def test_take_last_standard_case(self):
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            result = fs.take_last(2);
            print(result.count);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "2")

    def test_take_last_returns_last_n_in_order(self):
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            result = fs.order_ascending($.size).take_last(1);
            print(result.first().name);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "c")

    def test_take_last_count_exceeds_size_returns_all(self):
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            result = fs.take_last(100);
            print(result.count);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "3")

    def test_take_last_zero_returns_empty(self):
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            result = fs.take_last(0);
            print(result.count);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "0")

    def test_take_last_negative_count_raises_runtime_error(self):
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            fs.take_last(-1);
        }}
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "ValueError")

    # =========================== each ===========================

    def test_each_executes_for_every_element(self):
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            fs.each(print($.name));
        }}
        """
        output = self.run_and_capture_output(code)
        names = set(output.splitlines())
        self.assertEqual(names, {"a", "b", "c"})

    def test_each_does_not_return_value(self):
        """Assigning result of each() raises SemanticError."""
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            result = fs.each(print($.name));
        }}
        """
        with self.assertRaises(SemanticError):
            self.run_script(code)

    def test_each_with_move_to(self):
        dest = self.base_path / "archive"
        dest.mkdir()
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            fs.each($.move_to("{dest}"));
        }}
        """
        self.run_script(code)
        moved = list(dest.iterdir())
        self.assertEqual(len(moved), 3)
        self.assertEqual(len([f for f in self.base_path.iterdir() if f.is_file()]), 0)

    def test_each_chained_with_filter_and_where(self):
        dest = self.base_path / "txt_archive"
        dest.mkdir()
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}");
            fs.filter_files().where($.ext == ".txt").each($.move_to("{dest}"));
        }}
        """
        self.run_script(code)
        moved = list(dest.iterdir())
        self.assertEqual(len(moved), 2)

    # =========================== copy_to ===========================

    def test_fileset_copy_to_copies_all_files(self):
        dest = self.base_path / "copy_dest"
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            fs.copy_to("{dest}");
        }}
        """
        self.run_script(code)
        copied = [f for f in dest.iterdir() if f.is_file()]
        self.assertEqual(len(copied), 3)
        # originals still exist
        originals = [f for f in self.base_path.iterdir() if f.is_file()]
        self.assertEqual(len(originals), 3)

    def test_fileset_copy_to_creates_destination_if_not_exists(self):
        dest = self.base_path / "nonexistent" / "deep"
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            fs.copy_to("{dest}");
        }}
        """
        self.run_script(code)
        self.assertTrue(dest.exists())
        self.assertEqual(len(list(dest.iterdir())), 3)

    def test_fileset_copy_to_copies_directory_recursively(self):
        (self.base_path / "dir_x" / "nested.txt").write_text("nested")
        dest = self.base_path / "copy_dest"
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_dirs();
            fs.copy_to("{dest}");
        }}
        """
        self.run_script(code)
        self.assertTrue((dest / "dir_x" / "nested.txt").exists())

    def test_fileset_copy_to_fails_if_destination_is_a_file(self):
        dest_file = self.base_path / "dest_file.txt"
        dest_file.write_text("blocking")
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            fs.copy_to("{dest_file}");
        }}
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "IOError")

    def test_fileset_copy_to_result_is_new_fileset(self):
        dest = self.base_path / "dest"
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            result = fs.copy_to("{dest}");
            print(result.count);
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "3")

    def test_fileset_copy_to_fails_on_name_collision(self):
        """If destination already has a file with the same name, no files are copied."""
        dest = self.base_path / "dest"
        dest.mkdir()
        (dest / "a.txt").write_text("existing")
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            fs.copy_to("{dest}");
        }}
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "IOError")
        self.assertEqual(len(list(dest.iterdir())), 1)

    # =========================== move_to ===========================

    def test_fileset_move_to_moves_all_files(self):
        dest = self.base_path / "move_dest"
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            fs.move_to("{dest}");
        }}
        """
        self.run_script(code)
        self.assertEqual(len(list(dest.iterdir())), 3)
        originals = [f for f in self.base_path.iterdir() if f.is_file()]
        self.assertEqual(len(originals), 0)

    def test_fileset_move_to_creates_destination_if_not_exists(self):
        dest = self.base_path / "nonexistent_move"
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            fs.move_to("{dest}");
        }}
        """
        self.run_script(code)
        self.assertTrue(dest.exists())

    def test_fileset_move_to_moves_directory_recursively(self):
        (self.base_path / "dir_x" / "nested.txt").write_text("nested")
        dest = self.base_path / "move_dest"
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_dirs();
            fs.move_to("{dest}");
        }}
        """
        self.run_script(code)
        self.assertTrue((dest / "dir_x" / "nested.txt").exists())
        self.assertFalse((self.base_path / "dir_x").exists())

    def test_fileset_move_to_fails_if_destination_is_a_file(self):
        dest_file = self.base_path / "dest_file.txt"
        dest_file.write_text("blocking")
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            fs.move_to("{dest_file}");
        }}
        """
        with self.assertRaises(LoonError) as ctx:
            self.run_script(code)
        self.assertEqual(ctx.exception.code.item_name, "IOError")

    def test_fileset_move_to_fails_on_name_collision(self):
        """If destination already has a file with the same name, no files are moved."""
        dest = self.base_path / "dest"
        dest.mkdir()
        (dest / "a.txt").write_text("existing")
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            fs.move_to("{dest}");
        }}
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "IOError")
        originals = [f for f in self.base_path.iterdir() if f.is_file()]
        self.assertEqual(len(originals), 3)

    def test_fileset_move_to_result_is_new_fileset(self):
        dest = self.base_path / "dest"
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            result = fs.move_to("{dest}");
            print(result.count);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "3")

    # =========================== delete ===========================

    def test_fileset_delete_removes_all_files(self):
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            fs.delete(true);
        }}
        """
        self.run_script(code)
        files = [f for f in self.base_path.iterdir() if f.is_file()]
        self.assertEqual(len(files), 0)

    def test_fileset_delete_removes_directories(self):
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_dirs();
            fs.delete(true);
        }}
        """
        self.run_script(code)
        dirs = [d for d in self.base_path.iterdir() if d.is_dir()]
        self.assertEqual(len(dirs), 0)

    def test_fileset_delete_fails_if_element_does_not_exist(self):
        """If any element no longer exists, operation aborts without deleting anything."""
        ghost = self.base_path / "ghost.txt"
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            fs += File("{ghost}");
            fs.delete(true);
        }}
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "IOError")
        files = [f for f in self.base_path.iterdir() if f.is_file()]
        self.assertEqual(len(files), 3)

    def test_fileset_delete_result_is_new_fileset(self):
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            result = fs.delete(true);
            print(result.count);
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "3")


if __name__ == '__main__':
    unittest.main()
