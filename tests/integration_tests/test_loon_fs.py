import os
import shutil
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from tests.integration_tests.base_test import BaseLoonTest
from interpreter.exceptions import LoonRuntimeError, SemanticError

class _BaseLoonFSTest(BaseLoonTest):

    def setUp(self):
        """
        Creates temporary directory structure for each test.
        Automatically cleaned up after the test finishes.

        Structure:
        <base_path>/
        ├── file1.txt
        ├── symlink.txt -> file1.txt
        └── subdir/
            ├── file2.log
            └── subsubdir/
                └── file3.tmp
        """
        self.test_dir = tempfile.TemporaryDirectory()
        self.base_path = Path(self.test_dir.name)
        self.base_str = str(self.base_path)

        self.file1 = self.base_path / "file1.txt"
        self.file1.write_text("Hello, World!")

        self.subdir = self.base_path / "subdir"
        self.subdir.mkdir()

        self.symlink_path = self.base_path / "symlink.txt"
        self.symlink_path.symlink_to(self.file1)
        self.symlink_str = str(self.symlink_path)

        self.file2 = self.subdir / "file2.log"
        self.file2.write_text("Warning")

        self.subsubdir = self.subdir / "subsubdir"
        self.subsubdir.mkdir()

        self.file3 = self.subsubdir / "file3.tmp"
        self.file3.write_text("Deep")

    def tearDown(self):
        """Removes the temporary directory after the test."""
        self.test_dir.cleanup()


class TestLoonFileSystem(_BaseLoonFSTest):

    # =========================== FILE ===========================

    def test_file_attributes_are_read_only(self):
        """
        Tests if the properties of the File object are read-only.
        """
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
        """
        Tests parsing of .name, .ext and .fullname.
        """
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

    def test_file_path_resolution(self):
        """
        Tests whether .path property resolves symlinks properly.
        """
        code = f"""
        main() {{
            f = File("{self.symlink_str}");
            print(f.path);
        }}
        """
        output = self.run_and_capture_output(code)
        expected_resolved_path = str(self.file1.resolve())
        self.assertEqual(output, expected_resolved_path)

    def test_path_dots_normalization(self):
        """
        Tests whether the .path property correctly resolves dots.
        """
        messy_path = f"{self.base_str}/subdir/../subdir/./file2.log"
        
        code = f"""
        main() {{
            f = File("{messy_path}");
            print(f.path);
        }}
        """
        output = self.run_and_capture_output(code)
        expected_path = str(self.file2.resolve())
        self.assertEqual(output, expected_path)

    def test_multiple_slashes_normalization(self):
        """
        Tests if multiple consecutive slashes are normalized correctly.
        """
        messy_path = f"{self.base_str}///subdir///file2.log"
        
        code = f"""
        main() {{
            f = File("{messy_path}");
            print(f.path);
        }}
        """
        output = self.run_and_capture_output(code)
        expected_path = str(self.file2.resolve())
        self.assertEqual(output, expected_path)

    def test_file_size_and_allocated_size(self):
        """
        Tests .size and .allocated_size reads for existing and virtual files.
        """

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

    def test_file_non_existent_property(self):
        """
        Tests accessing a non-existent property on a File object.
        """

        code = f"""
        main() {{
            f = File("{self.base_str}/file1.txt");
            print(f.invalid_prop);
        }}
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
            
        self.assertIn("Cannot access property 'invalid_prop' on type 'File'", str(context.exception))

    # =========================== DIRECTORY ===========================

    def test_directory_attributes_are_read_only(self):
        """
        Tests if the properties of the Directory object are read-only.
        """

        code = f"""
        main() {{
            d = Directory("{self.base_str}/subdir");
            d.name = "new_name";
        }}
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("L-Value violation", str(context.exception))

    def test_directory_name_and_path(self):
        """
        Tests .name and .path properties.
        """
        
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
        """
        Tests that Directory normalizes complex paths correctly.
        """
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

    def test_directory_non_existent_property(self):
        """
        Tests accessing a non-existent property on a Directory object.
        """

        code = f"""
        main() {{
            d = Directory("{self.base_str}/subdir");
            print(d.ext); 
        }}
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
            
        self.assertIn("Cannot access property 'ext' on type 'Directory'", str(context.exception))

    # =========================== FILESET ===========================

    def test_fileset_alphabetical_ordering(self):
        """
        Tests if Fileset stores and iterates elements in alphabetical order (based on path).
        """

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
            str(self.subdir.resolve()),
            str(self.file2.resolve()),
            str(self.subsubdir.resolve()),
            str(self.file3.resolve())
        ])
        
        expected_output = "\n".join(expected_order)
        self.assertEqual(output, expected_output)
    
    def test_fileset_sorting_methods(self):
        # TODO: Test .order_by() and .order_descending() logic, verify return of a new set
        pass

    def test_fileset_duplicate_resolution(self):
        """
        Tests if Fileset correctly resolves duplicates.
        """

        code = f"""
        main() {{
            # there are 3 files, but one of them is a symlink
            fs = Fileset("{self.base_str}", 0);
            print(fs.count);
        }}
        """
        output = self.run_and_capture_output(code).strip()
        self.assertEqual(output, "2")

    def test_fileset_attributes(self):
        """
        Tests .count, .size, and .allocated_size attributes.
        """
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}", -1);
            
            # count | size | has_allocated_size
            print(fs.count, "|", fs.size, "|", fs.allocated_size >= fs.size);
        }}
        """
        output = self.run_and_capture_output(code).strip()
        self.assertEqual(output, "5|24|true")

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
        """
        Tests default scanning depth.
        """

        code = f"""
        main() {{
            fs_default = Fileset("{self.base_str}");
            fs_zero = Fileset("{self.base_str}", 0);
            
            print(fs_default.count, "|", fs_zero.count);
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "2|2")

    def test_fileset_positive_depth(self):
        """
        Tests positive scanning depth.
        """

        code = f"""
        main() {{
            fs_depth_1 = Fileset("{self.base_str}", 1);
            print(fs_depth_1.count);
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "4")

    def test_fileset_infinite_depth(self):
        """
        Tests scanning with no depth limit.
        """

        code = f"""
        main() {{
            fs_infinite = Fileset("{self.base_str}", -1);
            print(fs_infinite.count);
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "5")

    def test_fileset_max_depth_validation(self):
        """
        Tests invalid depth limit.
        """
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}", -5);
        }}
        """
        with self.assertRaises(LoonRuntimeError) as context:
            self.run_script(code)
            
        self.assertEqual(context.exception.loon_error.code.item_name, "ValueError")
        self.assertIn("cannot be less than -1", context.exception.loon_error.msg)

    @patch('interpreter.builtins.InterpreterConfig.max_recursion_depth', 1)
    def test_fileset_recursion_depth_below_the_limit(self):
        """
        Tests if recursion limit is respected (limit is set to 1, user requests depth = 1).
        """

        code = f"""
        main() {{
            fs = Fileset("{self.base_str}", 1);
            print(fs.count);
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "4")

    @patch('interpreter.builtins.InterpreterConfig.max_recursion_depth', 1)
    def test_fileset_recursion_limit_exceeded(self):
        """
        Tests if recursion limit is respected (limit is set to 1, user requests depth = -1).
        """

        code = f"""
        main() {{
            fs = Fileset("{self.base_str}", -1);
        }}
        """
        with self.assertRaises(LoonRuntimeError) as context:
            self.run_script(code)
            
        self.assertEqual(context.exception.loon_error.code.item_name, "LimitExceeded")
        self.assertIn("Maximum directory scanning depth (1)", context.exception.loon_error.msg)

@unittest.skip("Disk modifying methods are not yet implemented")
class TestLoonFSOperations(BaseLoonTest):
    def test_copy_to(self):
        # TODO: Test .copy_to() for File, Directory, and Fileset
        pass
        
    def test_move_to(self):
        # TODO: Test .move_to() and verify original files are deleted
        pass
        
    def test_delete(self):
        # TODO: Test .delete() for File, Directory, and Fileset
        pass
        
    def test_rename(self):
        # TODO: Test .rename() and verify ValueError on bad names (with slashes)
        pass
        
    def test_directory_navigation(self):
        # TODO: Test .up() and .down() methods
        pass

    def test_fileset_sorting_methods(self):
        # TODO: Test .order_by() and .order_descending() logic, verify return of a new set
        pass
        
    def test_fileset_filtering_methods(self):
        # TODO: Test .filter_files(), .filter_dirs(), and .where() expressions with '$'
        pass
        
    def test_fileset_set_operators(self):
        # TODO: Test +, -, +=, -= for adding/removing Filesets, Files, and Directories
        pass

class TestLoonFileOperations(_BaseLoonFSTest):

    def test_file_size_updates_after_write(self):
        """
        Tests whether file size will increase after changes between scans.
        """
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

    def test_file_create_standard(self):
        """
        Tests whether .create() creates an empty file on disk.
        """
        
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
        """
        Tests if .create() will raise an IOError when a file with that name already exists.
        """

        code = f"""
        main() {{
            f = File("{self.base_str}/file1.txt");
            f.create();
        }}
        """
        with self.assertRaises(LoonRuntimeError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.loon_error.code.item_name, "IOError")

    def test_file_create_fails_if_directory_exists(self):
        """
        Tests if .create() will raise an IOError when a directory with that name already exists.
        """
        
        code = f"""
        main() {{
            f = File("{self.base_str}/subdir");
            f.create();
        }}
        """
        with self.assertRaises(LoonRuntimeError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.loon_error.code.item_name, "IOError")

    def test_file_create_creates_missing_parent_directories(self):
        """
        Tests whether .create() resolves missing parent directories correctly.
        """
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
        """
        Tests whether .create() raises IOError when a parent path component is an existing file.
        """
        target = self.base_str + "/file1.txt/child.txt"
        
        code = f"""
        main() {{
            f = File("{target}");
            f.create();
        }}
        """
        with self.assertRaises(LoonRuntimeError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.loon_error.code.item_name, "IOError")

    def test_file_create_produces_empty_file(self):
        """
        Tests if a created file is empty.
        """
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
        self.assertEqual(Path(target).stat().st_size, 0)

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

    def test_file_copy_to_standard(self):
        """
        Tests .copy_to() standard case.
        """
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
        """
        Tets if .copy_to() creates destination directory if it doesn't exist.
        """
        dest_dir = self.base_str + "/new_dest"
        
        code = f"""
        main() {{
            f = File("{self.base_str}/file1.txt");
            f.copy_to("{dest_dir}");
        }}
        """
        self.assertFalse((Path(dest_dir)).exists())
        self.run_script(code)
        self.assertTrue((Path(dest_dir) / "file1.txt").exists())

    def test_file_copy_to_fails_if_destination_already_has_file(self):
        """
        Tests if .copy_to() raises IOError when the target file already exists.
        """
        dest_dir = self.base_str + "/dest"
        Path(dest_dir).mkdir()
        (Path(dest_dir) / "file1.txt").write_text("existing")
        
        code = f"""
        main() {{
            f = File("{self.base_str}/file1.txt");
            f.copy_to("{dest_dir}");
        }}
        """
        with self.assertRaises(LoonRuntimeError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.loon_error.code.item_name, "IOError")

    def test_file_copy_to_fails_when_parent_creation_conflicts(self):
        """
        Tests whether .copy_to() raises IOError when there is a parent conflict
        ."""
        dest_dir = self.base_str + "/file1.txt/subdir"
        
        code = f"""
        main() {{
            f = File("{self.base_str}/file2.log");
            f.copy_to("{dest_dir}");
        }}
        """
        with self.assertRaises(LoonRuntimeError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.loon_error.code.item_name, "IOError")

    def test_file_move_to_standard(self):
        """
        Tests .move_to() standard case.
        """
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
        """
        Tets if .move_to() creates destination directory if it doesn't exist.
        """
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
        """
        Tests if .move_to() raises IOError when the target file already exists.
        """
        dest_dir = self.base_str + "/dest"
        Path(dest_dir).mkdir()
        (Path(dest_dir) / "file1.txt").write_text("existing")
        
        code = f"""
        main() {{
            f = File("{self.base_str}/file1.txt");
            f.move_to("{dest_dir}");
        }}
        """
        with self.assertRaises(LoonRuntimeError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.loon_error.code.item_name, "IOError")

    def test_file_move_to_fails_when_parent_creation_conflicts(self):
        """
        Tests whether .move_to() raises IOError when there is a parent conflict
        """
        dest_dir = self.base_str + "/file1.txt/subdir"

        code = f"""
        main() {{
            f = File("{self.base_str}/subdir/file2.log");
            f.move_to("{dest_dir}");
        }}
        """
        with self.assertRaises(LoonRuntimeError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.loon_error.code.item_name, "IOError")

    def test_file_rename_standard(self):
        """
        Tests .rename() standard case.
        """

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
        """
        Tests if .rename() raises ValueError when path contains separators.
        """
        
        code = f"""
        main() {{
            f = File("{self.base_str}/file1.txt");
            f.rename("subdir/renamed.txt");
        }}
        """
        with self.assertRaises(LoonRuntimeError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.loon_error.code.item_name, "ValueError")

    def test_file_rename_fails_if_target_exists(self):
        """
        Tests if .rename() raises IOError when target already exists.
        """
        
        code = f"""
        main() {{
            f = File("{self.base_str}/file1.txt");
            f.rename("subdir");
        }}
        """
        with self.assertRaises(LoonRuntimeError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.loon_error.code.item_name, "IOError")

    def test_file_delete_standard(self):
        """
        Tests .delete() standard case.
        """
        
        code = f"""
        main() {{
            f = File("{self.base_str}/file1.txt");
            f.delete();
        }}
        """
        self.assertTrue(self.file1.exists())
        self.run_script(code)
        self.assertFalse(self.file1.exists())

    def test_file_delete_fails_if_file_does_not_exist(self):
        """
        Tests if .delete() raises IOError when target doesn't exist.
        """
        
        code = f"""
        main() {{
            f = File("{self.base_str}/ghost.txt");
            f.delete(true);
        }}
        """
        with self.assertRaises(LoonRuntimeError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.loon_error.code.item_name, "IOError")

    def test_file_delete_fails_if_path_is_directory(self):
        """
        Tests if .delete() on a File object raises IOError when target points to a directory.
        """
        
        code = f"""
        main() {{
            f = File("{self.base_str}/subdir");
            f.delete(true);
        }}
        """
        with self.assertRaises(LoonRuntimeError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.loon_error.code.item_name, "IOError")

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

    def test_file_void_method_assignment_raises_semantic_error(self):
        """
        Tests if assigning return of a void method raises SemanticError.
        """
        
        code = f"""
        main() {{
            f = File("{self.base_str}/new.txt");
            result = f.create();
        }}
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("void", str(context.exception).lower())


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
        with self.assertRaises(LoonRuntimeError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.loon_error.code.item_name, "ValueError")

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
        """
        Tests that .down() raises ValueError when child_name contains a path separator.
        """
        
        code = f"""
        main() {{
            d = Directory("{self.base_str}");
            child = d.down("a/b");
        }}
        """
        with self.assertRaises(LoonRuntimeError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.loon_error.code.item_name, "ValueError")

    def test_directory_exists(self):
        """
        Tests that exists() works for directory.
        """
        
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
        """
        Tests if .create() will raise an IOError if file with the same path exists.
        """

        code = f"""
        main() {{
            d = Directory("{self.base_str}/file1.txt");
            d.create();
        }}
        """
        with self.assertRaises(LoonRuntimeError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.loon_error.code.item_name, "IOError")

    def test_directory_create_fails_if_directory_exists(self):
        """
        Tests if .create() will raise an IOError if directory already exists.
        """
        code = f"""
        main() {{
            d = Directory("{self.base_str}/subdir");
            d.create();
        }}
        """
        with self.assertRaises(LoonRuntimeError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.loon_error.code.item_name, "IOError")

    def test_directory_create_creates_missing_parents(self):
        """
        Tests if .create() creates all missing parent directories.
        """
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
        """
        Tests if .create() raises IOError when a parent path component is an existing file.
        """
        target = self.base_str + "/file1.txt/child_dir"
        
        code = f"""
        main() {{
            d = Directory("{target}");
            d.create();
        }}
        """
        with self.assertRaises(LoonRuntimeError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.loon_error.code.item_name, "IOError")

    def test_directory_create_produces_empty_directory(self):
        """
        Tests that created directory is empty and contains no children.
        """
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
        """
        Tests .copy_to() standard case.
        """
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
        """
        Tests whether .copy_to() creates destination directory when it doesn't exist.
        """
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
        """
        Tests if .copy_to() raises IOError when a directory with the same name already exists.
        """
        dest = self.base_str + "/dest"
        Path(dest).mkdir()
        (Path(dest) / "subdir").mkdir()

        code = f"""
        main() {{
            d = Directory("{self.base_str}/subdir");
            d.copy_to("{dest}");
        }}
        """
        with self.assertRaises(LoonRuntimeError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.loon_error.code.item_name, "IOError")

    def test_directory_copy_to_fails_when_parent_creation_conflicts(self):
        """
        Tests if .copy_to() raises IOError when a parent path is an existing file.
        """
        dest = self.base_str + "/file1.txt/nested"
        
        code = f"""
        main() {{
            d = Directory("{self.base_str}/subdir");
            d.copy_to("{dest}");
        }}
        """
        with self.assertRaises(LoonRuntimeError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.loon_error.code.item_name, "IOError")

    def test_directory_move_to_standard(self):
        """
        Tests .move_to() standard use case.
        """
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
        """
        Tests if .move_to() creates missing destination directory.
        """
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
        """
        Tests if .move_to() raises IOError when a directory with the same name already exists.
        """
        dest = self.base_str + "/dest"
        Path(dest).mkdir()
        (Path(dest) / "subdir").mkdir()
        
        code = f"""
        main() {{
            d = Directory("{self.base_str}/subdir");
            d.move_to("{dest}");
        }}
        """
        with self.assertRaises(LoonRuntimeError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.loon_error.code.item_name, "IOError")

    def test_directory_move_to_fails_when_parent_creation_conflicts(self):
        """
        Tests whether .move_to() resolves parent conflicts correctly.
        """
        dest = self.base_str + "/file1.txt/nested"
        
        code = f"""
        main() {{
            d = Directory("{self.base_str}/subdir");
            d.move_to("{dest}");
        }}
        """
        with self.assertRaises(LoonRuntimeError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.loon_error.code.item_name, "IOError")

    def test_directory_rename_standard(self):
        """
        Tests .rename() standard use case.
        """
        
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
        """
        Tests if .rename() raises ValueError when new name contains path separator.
        """

        code = f"""
        main() {{
            d = Directory("{self.base_str}/subdir");
            d.rename("a/b");
        }}
        """
        with self.assertRaises(LoonRuntimeError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.loon_error.code.item_name, "ValueError")

    def test_directory_rename_fails_if_target_exists(self):
        """
        Tests if .rename() raises IOError when a file/directory with that name already exists.
        """
        
        code = f"""
        main() {{
            d = Directory("{self.base_str}/subdir");
            d.rename("file1.txt");
        }}
        """
        with self.assertRaises(LoonRuntimeError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.loon_error.code.item_name, "IOError")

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

    def test_directory_delete_fails_if_directory_does_not_exist(self):
        """
        Tests if .delete() raises IOError when target directory doesn't exist.
        """

        code = f"""
        main() {{
            d = Directory("{self.base_str}/ghost_dir");
            d.delete(true);
        }}
        """
        with self.assertRaises(LoonRuntimeError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.loon_error.code.item_name, "IOError")

    def test_directory_delete_fails_if_path_is_file(self):
        """
        Tests if .delete() on a Directory object raises IOError when the path points to a file.
        """
        code = f"""
        main() {{
            d = Directory("{self.base_str}/file1.txt");
            d.delete(true);
        }}
        """
        with self.assertRaises(LoonRuntimeError) as context:
            self.run_script(code)
        self.assertEqual(context.exception.loon_error.code.item_name, "IOError")

    def test_directory_delete_permanent(self):
        """
        Tests if .delete(true) removes the directory from disk.
        """
        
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
        """
        Tests if .delete() recursively removes the directory content.
        """
        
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
        """
        Tests if assigning result of a void method raises SemanticError.
        """
        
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
    