import unittest
from pathlib import Path

from tests.integration_tests.test_loon_fs import _BaseLoonFSTest
from interpreter.exceptions import LoonError, SemanticError


class TestLoonDirectoryProperties(_BaseLoonFSTest):

    def test_directory_attributes_are_read_only(self):
        """Tests if the properties of the Directory object are read-only."""

        code = f"""
        main() {{
            d = Directory("{self.base_str}/subdir");
            d.name = "new_name";
        }}
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("L-Value violation", str(context.exception))

    def test_directory_non_existent_property(self):
        """Tests accessing a non-existent property on a Directory object."""

        code = f"""
        main() {{
            d = Directory("{self.base_str}/subdir");
            print(d.ext);
        }}
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)

        self.assertIn("Cannot access property 'ext' on type 'Directory'", str(context.exception))

    def test_directory_name_and_path(self):
        """Tests .name and .path properties."""

        code = f"""
        main() {{
            d = Directory("{self.base_str}/subdir");
            print(d.name, "|", d.path);
        }}
        """
        output = self.run_and_capture_output(code)
        expected_path = str(self.subdir.resolve())
        self.assertEqual(output, f"subdir|{expected_path}")

    def test_directory_normalization(self):
        """Tests that Directory normalizes complex paths correctly."""
        messy_path = f"{self.base_str}///subdir///..///subdir/"

        code = f"""
        main() {{
            d = Directory("{messy_path}");
            print(d.path);
        }}
        """
        output = self.run_and_capture_output(code)
        expected_path = str(self.subdir.resolve())
        self.assertEqual(output, expected_path)

    def test_directory_snapshot_original_unchanged_after_rename(self):
        """Original Directory object retains its path after rename."""
        code = f"""
        main() {{
            original = Directory("{self.base_str}/subdir");
            original_path = original.path;
            renamed = original.rename("renamed_dir");
            print(original.path == original_path);
            print(renamed.path == original_path);
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "true\nfalse")

    def test_directory_snapshot_original_unchanged_after_move(self):
        """Original Directory object retains its path after move_to."""
        dest_dir = self.base_str + "/dest"
        code = f"""
        main() {{
            original = Directory("{self.base_str}/subdir");
            original_path = original.path;
            moved = original.move_to("{dest_dir}");
            print(original.path == original_path);
            print(moved.path == original_path);
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "true\nfalse")

    def test_directory_snapshot_original_unchanged_after_copy(self):
        """Original Directory object retains its path after copy_to."""
        dest_dir = self.base_str + "/dest"
        code = f"""
        main() {{
            original = Directory("{self.base_str}/subdir");
            original_path = original.path;
            copied = original.copy_to("{dest_dir}");
            print(original.path == original_path);
            print(copied.path == original_path);
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "true\nfalse")

    def test_directory_snapshot_original_unchanged_after_delete(self):
        """Original Directory object retains its name after delete."""
        code = f"""
        main() {{
            original = Directory("{self.base_str}/subdir");
            original_name = original.name;
            deleted = original.delete(true);
            print(original.name == original_name);
            print(deleted.name == original_name);
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "true\ntrue")


class TestLoonDirectoryOperations(_BaseLoonFSTest):

    def test_directory_up_standard(self):
        """
        Tests .up() standard case.
        """

        code = f"""
        main() {{
            d = Directory("{self.base_str}/subdir");
            parent = d.up();
            print(parent.path);
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, self.base_str)

    def test_directory_up_from_root_raises_value_error(self):
        """
        Tests if .up() raises ValueError when there's no parent.
        """

        code = """
        main() {
            d = Directory("/");
            d.up();
        }
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "ValueError")

    def test_directory_down_standard(self):
        """
        Tests .down() standard case.
        """
        code = f"""

        main() {{
            d = Directory("{self.base_str}");
            child = d.down("subdir");
            print(child.path);
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, str(self.subdir.resolve()))

    def test_directory_down_non_existent_child(self):
        """Test that .down() works even if the child does not exist on disk."""
        code = f"""

        main() {{
            d = Directory("{self.base_str}");
            child = d.down("ghost_child");
            print(child.exists());
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "false")

    def test_directory_down_rejects_path_separator(self):
        """Tests that .down() raises ValueError when child_name contains a path separator."""

        code = f"""
        main() {{
            d = Directory("{self.base_str}");
            child = d.down("a/b");
        }}
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "ValueError")

    def test_directory_exists(self):
        """Tests that exists() works for directory."""

        code = f"""
        main() {{
            real = Directory("{self.base_str}/subdir");
            ghost = Directory("{self.base_str}/no_such_dir");
            print(real.exists(), " ", ghost.exists());
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "true false")

    def test_directory_create_standard(self):
        """create() creates an empty directory on disk."""

        target = self.base_str + "/new_dir"
        code = f"""
        main() {{
            d = Directory("{target}");
            d.create();
            print(d.exists());
        }}
        """
        self.assertFalse(Path(target).exists())
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "true")
        self.assertTrue(Path(target).is_dir())

    def test_directory_create_fails_if_file_exists(self):
        """Tests if .create() will raise an IOError if file with the same path exists."""

        code = f"""
        main() {{
            d = Directory("{self.base_str}/file1.txt");
            d.create();
        }}
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "IOError")

    def test_directory_create_fails_if_directory_exists(self):
        """Tests if .create() will raise an IOError if directory already exists."""

        code = f"""
        main() {{
            d = Directory("{self.base_str}/subdir");
            d.create();
        }}
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "IOError")

    def test_directory_create_creates_missing_parents(self):
        """Tests if .create() creates all missing parent directories."""

        target = self.base_str + "/a/b/c"

        code = f"""
        main() {{
            d = Directory("{target}");
            print(d.exists());
            d.create();
            print(d.exists());
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "false\ntrue")

    def test_directory_create_fails_when_parent_conflicts_with_existing_file(self):
        """Tests if .create() raises IOError when a parent path component is an existing file."""

        target = self.base_str + "/file1.txt/child_dir"

        code = f"""
        main() {{
            d = Directory("{target}");
            d.create();
        }}
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "IOError")

    def test_directory_create_produces_empty_directory(self):
        """Tests that created directory is empty and contains no children."""

        target = self.base_str + "/empty_dir"
        code = f"""
        main() {{
            d = Directory("{target}");
            d.create();
            fs = Fileset("{target}", 0);
            print(fs.count);
        }}
        """
        self.assertFalse(Path(target).exists())
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "0")

    def test_directory_copy_to_standard(self):
        """Tests .copy_to() standard case."""

        dest = self.base_str + "/dest"
        Path(dest).mkdir()

        code = f"""
        main() {{
            d = Directory("{self.base_str}/subdir");
            d.copy_to("{dest}");
        }}
        """
        self.assertTrue(self.subdir.exists())
        self.assertFalse((Path(dest) / "subdir").exists())
        self.run_script(code)
        self.assertTrue((Path(dest) / "subdir").is_dir())
        self.assertTrue(self.subdir.exists())

    def test_directory_copy_to_creates_missing_destination(self):
        """Tests whether .copy_to() creates destination directory when it doesn't exist."""

        dest = self.base_str + "/new_dest"

        code = f"""
        main() {{
            d = Directory("{self.base_str}/subdir");
            d.copy_to("{dest}");
        }}
        """
        self.assertFalse(Path(dest).exists())
        self.run_script(code)
        self.assertTrue((Path(dest) / "subdir").is_dir())

    def test_directory_copy_to_fails_if_destination_already_has_directory(self):
        """Tests if .copy_to() raises IOError when a directory with the same name already exists."""

        dest = self.base_str + "/dest"
        Path(dest).mkdir()
        (Path(dest) / "subdir").mkdir()

        code = f"""
        main() {{
            d = Directory("{self.base_str}/subdir");
            d.copy_to("{dest}");
        }}
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "IOError")

    def test_directory_copy_to_fails_when_parent_creation_conflicts(self):
        """Tests if .copy_to() raises IOError when a parent path is an existing file."""

        dest = self.base_str + "/file1.txt/nested"

        code = f"""
        main() {{
            d = Directory("{self.base_str}/subdir");
            d.copy_to("{dest}");
        }}
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "IOError")

    def test_directory_copy_to_returns_new_directory_at_destination(self):
        """copy_to() returns a new Directory object pointing to the copy's location."""
        
        dest_dir = self.base_str + "/dest"
        Path(dest_dir).mkdir()
        code = f"""
        main() {{
            d = Directory("{self.base_str}/subdir");
            copy = d.copy_to("{dest_dir}");
            print(copy.path);
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, str(Path(dest_dir) / "subdir"))

    def test_directory_move_to_standard(self):
        """Tests .move_to() standard use case."""

        dest = self.base_str + "/dest"
        Path(dest).mkdir()

        code = f"""
        main() {{
            d = Directory("{self.base_str}/subdir");
            d.move_to("{dest}");
        }}
        """
        self.assertTrue(self.subdir.exists())
        self.assertFalse((Path(dest) / "subdir").exists())
        self.run_script(code)
        self.assertTrue((Path(dest) / "subdir").is_dir())
        self.assertFalse(self.subdir.exists())

    def test_directory_move_to_creates_missing_destination(self):
        """Tests if .move_to() creates missing destination directory."""

        dest = self.base_str + "/new_dest"

        code = f"""
        main() {{
            d = Directory("{self.base_str}/subdir");
            d.move_to("{dest}");
        }}
        """
        self.assertFalse(Path(dest).exists())
        self.run_script(code)
        self.assertTrue((Path(dest) / "subdir").is_dir())
        self.assertFalse(self.subdir.exists())

    def test_directory_move_to_fails_if_destination_already_has_directory(self):
        """Tests if .move_to() raises IOError when a directory with the same name already exists."""

        dest = self.base_str + "/dest"
        Path(dest).mkdir()
        (Path(dest) / "subdir").mkdir()

        code = f"""
        main() {{
            d = Directory("{self.base_str}/subdir");
            d.move_to("{dest}");
        }}
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "IOError")

    def test_directory_move_to_fails_when_parent_creation_conflicts(self):
        """Tests whether .move_to() resolves parent conflicts correctly."""

        dest = self.base_str + "/file1.txt/nested"

        code = f"""
        main() {{
            d = Directory("{self.base_str}/subdir");
            d.move_to("{dest}");
        }}
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "IOError")

    def test_directory_rename_standard(self):
        """Tests .rename() standard use case."""

        code = f"""
        main() {{
            d = Directory("{self.base_str}/subdir");
            d.rename("renamed_dir");
        }}
        """
        self.assertTrue(self.subdir.exists())
        self.assertFalse((self.base_path / "renamed_dir").exists())
        self.run_script(code)
        self.assertTrue((self.base_path / "renamed_dir").is_dir())
        self.assertFalse(self.subdir.exists())

    def test_directory_rename_fails_with_path_separator(self):
        """Tests if .rename() raises ValueError when new name contains path separator."""

        code = f"""
        main() {{
            d = Directory("{self.base_str}/subdir");
            d.rename("a/b");
        }}
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "ValueError")

    def test_directory_rename_fails_if_target_exists(self):
        """Tests if .rename() raises IOError when a file/directory with that name already exists."""

        code = f"""
        main() {{
            d = Directory("{self.base_str}/subdir");
            d.rename("file1.txt");
        }}
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "IOError")

    def test_directory_rename_fails_with_empty_name(self):
        for invalid in ['""', '"."', '".."']:
            with self.subTest(name=invalid):
                code = f"""
                main() {{
                    d = Directory("{self.base_str}/subdir");
                    d.rename({invalid});
                }}
                """
                with self.assertRaises(LoonError) as context:
                    self.run_script(code)
                self.assertEqual(context.exception.code.item_name, "ValueError")

    def test_directory_rename_fails_if_directory_does_not_exist(self):
        code = f"""
        main() {{
            d = Directory("{self.base_str}/ghost_dir");
            d.rename("new_name");
        }}
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "IOError")

    def test_directory_delete_standard(self):
        """Tests .delete() standard use case."""

        code = f"""
        main() {{
            d = Directory("{self.base_str}/subdir");
            d.delete();
        }}
        """
        self.assertTrue(self.subdir.exists())
        self.run_script(code)
        self.assertFalse(self.subdir.exists())

    def test_directory_delete_returns_snapshot_with_zero_size(self):
        code = f"""
        main() {{
            d = Directory("{self.base_str}/subdir");
            snapshot = d.delete(true);
            print(snapshot.name);
            print(snapshot.exists());
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "subdir\nfalse")

    def test_directory_delete_fails_if_directory_does_not_exist(self):
        """Tests if .delete() raises IOError when target directory doesn't exist."""

        code = f"""
        main() {{
            d = Directory("{self.base_str}/ghost_dir");
            d.delete(true);
        }}
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "IOError")

    def test_directory_delete_fails_if_path_is_file(self):
        """Tests if .delete() on a Directory object raises IOError when the path points to a file."""

        code = f"""
        main() {{
            d = Directory("{self.base_str}/file1.txt");
            d.delete(true);
        }}
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "IOError")

    def test_directory_delete_permanent(self):
        """Tests if .delete(true) removes the directory from disk."""

        code = f"""
        main() {{
            d = Directory("{self.base_str}/subdir");
            d.delete(true);
        }}
        """
        self.assertTrue(self.subdir.exists())
        self.run_script(code)
        self.assertFalse(self.subdir.exists())

    def test_directory_delete_is_recursive(self):
        """Tests if .delete() recursively removes the directory content."""

        code = f"""
        main() {{
            d = Directory("{self.base_str}/subdir");
            d.delete(true);
        }}
        """
        self.assertTrue(self.subdir.exists())
        self.assertTrue(self.subsubdir.exists())
        self.assertTrue(self.file2.exists())
        self.assertTrue(self.file3.exists())
        self.run_script(code)
        self.assertFalse(self.subdir.exists())
        self.assertFalse(self.subsubdir.exists())
        self.assertFalse(self.file2.exists())
        self.assertFalse(self.file3.exists())

    def test_directory_void_method_assignment_raises_semantic_error(self):
        """Tests if assigning result of a void method raises SemanticError."""

        code = f"""
        main() {{
            d = Directory("{self.base_str}/new_dir");
            result = d.create();
        }}
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("void", str(context.exception).lower())


if __name__ == '__main__':
    unittest.main()
