import unittest
from pathlib import Path

from tests.integration_tests.test_loon_fs import _BaseLoonFSTest
from interpreter.exceptions import LoonError, SemanticError


class TestLoonFileProperties(_BaseLoonFSTest):

    def test_file_attributes_are_read_only(self):
        """Tests if the properties of the File object are read-only."""
        code = f"""
        main() {{
            f = File("{self.base_str}/file1.txt");
            f.size = 100;
        }}
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("L-Value violation", str(context.exception))

    def test_file_name_ext_fullname_parsing(self):
        """Tests parsing of .name, .ext and .fullname."""
        code = """
        main() {
            f1 = File("/virtual/document.pdf");
            f2 = File("/virtual/Makefile");
            f3 = File("/virtual/.bashrc");
            f4 = File("/virtual/archive.tar.gz");
            print(f1.name, "|", f1.ext, "|", f1.fullname);
            print(f2.name, "|", f2.ext, "|", f2.fullname);
            print(f3.name, "|", f3.ext, "|", f3.fullname);
            print(f4.name, "|", f4.ext, "|", f4.fullname);
        }
        """
        output = self.run_and_capture_output(code).split('\n')
        self.assertEqual(output[0], "document|.pdf|document.pdf")
        self.assertEqual(output[1], "Makefile||Makefile")
        self.assertEqual(output[2], ".bashrc||.bashrc")
        self.assertEqual(output[3], "archive.tar|.gz|archive.tar.gz")

    def test_file_path_keeps_symlinks_own_location(self):
        """Tests that .path refers to the symlink itself, not to its target."""
        code = f"""
        main() {{
            f = File("{self.symlink_str}");
            print(f.path);
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, self.symlink_str)
        self.assertNotEqual(output, str(self.file1.resolve()))

    def test_file_path_normalizes_dots(self):
        """Tests whether the .path property correctly resolves dots."""
        messy_path = f"{self.base_str}/subdir/../subdir/./file2.log"
        code = f"""
        main() {{
            f = File("{messy_path}");
            print(f.path);
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, str(self.file2.resolve()))

    def test_file_path_normalizes_multiple_slashes(self):
        """Tests if multiple consecutive slashes are normalized correctly."""
        messy_path = f"{self.base_str}///subdir///file2.log"
        code = f"""
        main() {{
            f = File("{messy_path}");
            print(f.path);
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, str(self.file2.resolve()))

    def test_file_size_and_allocated_size(self):
        """Tests .size and .allocated_size for existing and virtual files."""
        code = f"""
        main() {{
            real = File("{self.base_str}/file1.txt");
            ghost = File("{self.base_str}/ghost.txt");
            print(real.size, "|", ghost.size);
            print(real.allocated_size >= real.size, "|", ghost.allocated_size);
        }}
        """
        output = self.run_and_capture_output(code).split('\n')
        self.assertEqual(output[0], "13|0")
        self.assertEqual(output[1], "true|0")

    def test_file_non_existent_property_raises_error(self):
        """Tests accessing a non-existent property on a File object."""
        code = f"""
        main() {{
            f = File("{self.base_str}/file1.txt");
            print(f.invalid_prop);
        }}
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("Cannot access property 'invalid_prop' on type 'File'", str(context.exception))

    def test_file_snapshot_original_unchanged_after_rename(self):
        """Original File object retains its path after rename."""
        code = f"""
        main() {{
            original = File("{self.base_str}/file1.txt");
            original_path = original.path;
            renamed = original.rename("renamed.txt");
            print(original.path == original_path);
            print(renamed.path == original_path);
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "true\nfalse")

    def test_file_snapshot_original_unchanged_after_move(self):
        """Original File object retains its path after move_to."""
        dest_dir = self.base_str + "/dest"
        code = f"""
        main() {{
            original = File("{self.base_str}/file1.txt");
            original_path = original.path;
            moved = original.move_to("{dest_dir}");
            print(original.path == original_path);
            print(moved.path == original_path);
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "true\nfalse")

    def test_file_snapshot_original_unchanged_after_copy(self):
        """Original File object retains its path after copy_to."""
        dest_dir = self.base_str + "/dest"
        code = f"""
        main() {{
            original = File("{self.base_str}/file1.txt");
            original_path = original.path;
            copied = original.copy_to("{dest_dir}");
            print(original.path == original_path);
            print(copied.path == original_path);
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "true\nfalse")

    def test_file_snapshot_original_unchanged_after_delete(self):
        """Original File object retains its size after delete — snapshot behavior."""
        code = f"""
        main() {{
            original = File("{self.base_str}/file1.txt");
            original_size = original.size;
            deleted = original.delete(true);
            print(original.size == original_size);
            print(deleted.size);
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "true\n0")


class TestLoonFileOperations(_BaseLoonFSTest):

    def test_file_size_updates_after_write(self):
        """Tests whether file size will increase after changes between scans."""

        original_size = self.file1.stat().st_size
        code = f"""
        main() {{
            f = File("{self.base_str}/file1.txt");
            print(f.size);
        }}
        """
        output1 = self.run_and_capture_output(code)
        self.assertEqual(output1, str(original_size))
        self.file1.write_text("extended content.")
        output2 = self.run_and_capture_output(code)
        new_size = self.file1.stat().st_size
        self.assertEqual(output2, str(new_size))
        self.assertGreater(new_size, original_size)

    def test_file_exists(self):
        """Tests that .exists() works."""

        code = f"""
        main() {{
            real = File("{self.base_str}/file1.txt");
            ghost = File("{self.base_str}/no_such_file.txt");
            print(real.exists(), " ", ghost.exists());
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "true false")

    def test_file_create_standard(self):
        """Tests whether .create() creates an empty file on disk."""

        target = self.base_str + "/new_file.txt"
        code = f"""
        main() {{
            f = File("{target}");
            print(f.exists());
            f.create();
            print(f.exists());
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "false\ntrue")
        self.assertEqual(Path(target).stat().st_size, 0)

    def test_file_create_fails_if_file_exists(self):
        """Tests if .create() raises IOError when file already exists."""

        code = f"""
        main() {{
            f = File("{self.base_str}/file1.txt");
            f.create();
        }}
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "IOError")

    def test_file_create_fails_if_directory_exists(self):
        """Tests if .create() raises IOError when a directory with that name exists."""

        code = f"""
        main() {{
            f = File("{self.base_str}/subdir");
            f.create();
        }}
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "IOError")

    def test_file_create_creates_missing_parent_directories(self):
        """Tests whether .create() resolves missing parent directories correctly."""

        target_dir = self.base_str + "/a/b/c"
        target_file = target_dir + "/new_file.txt"
        code = f"""
        main() {{
            f = File("{target_file}");
            d = Directory("{target_dir}");
            print(d.exists());
            f.create();
            print(f.exists());
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "false\ntrue")

    def test_file_create_fails_when_parent_conflicts_with_existing_file(self):
        """Tests whether .create() raises IOError when a parent path is an existing file."""

        target = self.base_str + "/file1.txt/child.txt"
        code = f"""
        main() {{
            f = File("{target}");
            f.create();
        }}
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "IOError")

    def test_file_create_produces_empty_file(self):
        """Tests if a created file is empty."""
        target = self.base_str + "/empty.txt"
        code = f"""
        main() {{
            f = File("{target}");
            print(f.exists());
            f.create();
            print(f.size);
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "false\n0")

    def test_file_void_method_assignment_raises_semantic_error(self):
        """Tests if assigning return of a void method raises SemanticError."""

        code = f"""
        main() {{
            f = File("{self.base_str}/new.txt");
            result = f.create();
        }}
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("void", str(context.exception))

    def test_file_copy_to_standard(self):
        """Tests .copy_to() standard case."""

        dest_dir = self.base_str + "/dest"
        Path(dest_dir).mkdir()
        code = f"""
        main() {{
            f = File("{self.base_str}/file1.txt");
            f.copy_to("{dest_dir}");
        }}
        """
        self.assertFalse((Path(dest_dir) / "file1.txt").exists())
        self.run_script(code)
        self.assertTrue((Path(dest_dir) / "file1.txt").exists())
        self.assertTrue(self.file1.exists())

    def test_file_copy_to_creates_missing_destination(self):
        """Tests if .copy_to() creates destination directory if it doesn't exist."""
        dest_dir = self.base_str + "/new_dest"
        code = f"""
        main() {{
            f = File("{self.base_str}/file1.txt");
            f.copy_to("{dest_dir}");
        }}
        """
        self.assertFalse(Path(dest_dir).exists())
        self.run_script(code)
        self.assertTrue((Path(dest_dir) / "file1.txt").exists())

    def test_file_copy_to_fails_if_destination_already_has_file(self):
        """Tests if .copy_to() raises IOError when target file already exists."""
        dest_dir = self.base_str + "/dest"
        Path(dest_dir).mkdir()
        (Path(dest_dir) / "file1.txt").write_text("existing")
        code = f"""
        main() {{
            f = File("{self.base_str}/file1.txt");
            f.copy_to("{dest_dir}");
        }}
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "IOError")

    def test_file_copy_to_fails_when_parent_creation_conflicts(self):
        """Tests whether .copy_to() raises IOError when there is a parent conflict."""
        dest_dir = self.base_str + "/file1.txt/subdir"
        code = f"""
        main() {{
            f = File("{self.base_str}/subdir/file2.log");
            f.copy_to("{dest_dir}");
        }}
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "IOError")

    def test_file_copy_to_returns_new_file_at_destination(self):
        """copy_to() returns a new File object pointing to the copy's location."""
        dest_dir = self.base_str + "/dest"
        Path(dest_dir).mkdir()
        code = f"""
        main() {{
            f = File("{self.base_str}/file1.txt");
            copy = f.copy_to("{dest_dir}");
            print(copy.path);
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, str(Path(dest_dir) / "file1.txt"))

    def test_file_move_to_standard(self):
        """Tests .move_to() standard case."""
        dest_dir = self.base_str + "/dest"
        Path(dest_dir).mkdir()
        code = f"""
        main() {{
            f = File("{self.base_str}/file1.txt");
            f.move_to("{dest_dir}");
        }}
        """
        self.assertFalse((Path(dest_dir) / "file1.txt").exists())
        self.run_script(code)
        self.assertTrue((Path(dest_dir) / "file1.txt").exists())
        self.assertFalse(self.file1.exists())

    def test_file_move_to_creates_missing_destination(self):
        """Tests if .move_to() creates destination directory if it doesn't exist."""
        dest_dir = self.base_str + "/new_dest"
        code = f"""
        main() {{
            f = File("{self.base_str}/file1.txt");
            f.move_to("{dest_dir}");
        }}
        """
        self.assertFalse(Path(dest_dir).exists())
        self.run_script(code)
        self.assertTrue((Path(dest_dir) / "file1.txt").exists())
        self.assertFalse(self.file1.exists())

    def test_file_move_to_fails_if_destination_already_has_file(self):
        """Tests if .move_to() raises IOError when target file already exists."""
        dest_dir = self.base_str + "/dest"
        Path(dest_dir).mkdir()
        (Path(dest_dir) / "file1.txt").write_text("existing")
        code = f"""
        main() {{
            f = File("{self.base_str}/file1.txt");
            f.move_to("{dest_dir}");
        }}
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "IOError")

    def test_file_move_to_fails_when_parent_creation_conflicts(self):
        """Tests whether .move_to() raises IOError when there is a parent conflict."""
        dest_dir = self.base_str + "/file1.txt/subdir"
        code = f"""
        main() {{
            f = File("{self.base_str}/subdir/file2.log");
            f.move_to("{dest_dir}");
        }}
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "IOError")

    def test_file_rename_standard(self):
        """Tests .rename() standard case."""

        code = f"""
        main() {{
            f = File("{self.base_str}/file1.txt");
            f.rename("renamed.txt");
        }}
        """
        self.assertTrue(self.file1.exists())
        self.assertFalse((self.base_path / "renamed.txt").exists())
        self.run_script(code)
        self.assertTrue((self.base_path / "renamed.txt").exists())
        self.assertFalse(self.file1.exists())

    def test_file_rename_fails_with_path_separator(self):
        """Tests if .rename() raises ValueError when name contains separators."""

        code = f"""
        main() {{
            f = File("{self.base_str}/file1.txt");
            f.rename("subdir/renamed.txt");
        }}
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "ValueError")

    def test_file_rename_fails_if_target_exists(self):
        """Tests if .rename() raises IOError when target already exists."""

        code = f"""
        main() {{
            f = File("{self.base_str}/file1.txt");
            f.rename("subdir");
        }}
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "IOError")

    def test_file_rename_fails_with_empty_name(self):
        for invalid in ['""', '"."', '".."']:
            with self.subTest(name=invalid):
                code = f"""
                main() {{
                    f = File("{self.base_str}/file1.txt");
                    f.rename({invalid});
                }}
                """
                with self.assertRaises(LoonError) as context:
                    self.run_script(code)
                self.assertEqual(context.exception.code.item_name, "ValueError")

    def test_file_rename_fails_if_file_does_not_exist(self):
        code = f"""
        main() {{
            f = File("{self.base_str}/ghost.txt");
            f.rename("new_name.txt");
        }}
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "IOError")

    def test_file_delete_standard(self):
        """Tests .delete() standard case."""

        code = f"""
        main() {{
            f = File("{self.base_str}/file1.txt");
            f.delete();
        }}
        """
        self.assertTrue(self.file1.exists())
        self.run_script(code)
        self.assertFalse(self.file1.exists())

    def test_file_delete_permanent(self):
        """Tests if .delete(true) removes the file from disk."""

        code = f"""
        main() {{
            f = File("{self.base_str}/file1.txt");
            f.delete(true);
        }}
        """
        self.assertTrue(self.file1.exists())
        self.run_script(code)
        self.assertFalse(self.file1.exists())

    def test_file_delete_returns_snapshot_with_zero_size(self):
        code = f"""
        main() {{
            f = File("{self.base_str}/file1.txt");
            snapshot = f.delete(true);
            print(snapshot.size);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "0")

    def test_file_delete_fails_if_file_does_not_exist(self):
        """Tests if .delete() raises IOError when target doesn't exist."""

        code = f"""
        main() {{
            f = File("{self.base_str}/ghost.txt");
            f.delete(true);
        }}
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "IOError")

    def test_file_delete_fails_if_path_is_directory(self):
        """Tests if .delete() on a File object raises IOError when target is a directory."""
        
        code = f"""
        main() {{
            f = File("{self.base_str}/subdir");
            f.delete(true);
        }}
        """
        with self.assertRaises(LoonError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.code.item_name, "IOError")


    def test_allocated_size_falls_back_to_zero_without_st_blocks(self):
        """On platforms without st_blocks, allocated_size returns 0 with a RuntimeWarning."""
        import warnings
        import tempfile
        import stat
        from pathlib import Path
        from unittest.mock import patch, MagicMock
        from interpreter.loon_types import LoonFile

        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "f.txt"
            p.write_bytes(b"hello")

            mock_stat = MagicMock(spec=["st_size", "st_mode"])
            mock_stat.st_size = 5
            mock_stat.st_mode = stat.S_IFREG

            with patch.object(Path, "is_file", return_value=True):
                with patch.object(Path, "stat", return_value=mock_stat):
                    with warnings.catch_warnings(record=True) as caught:
                        warnings.simplefilter("always")
                        f = LoonFile(str(p))

            self.assertEqual(f.size, 5)
            self.assertEqual(f.allocated_size, 0)
            self.assertTrue(any(issubclass(w.category, RuntimeWarning) for w in caught))


if __name__ == '__main__':
    unittest.main()
