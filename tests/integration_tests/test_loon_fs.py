import os
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from tests.integration_tests.base_test import BaseLoonTest
from interpreter.exceptions import LoonRuntimeError, SemanticError

class TestLoonFileSystem(BaseLoonTest):

    # ======================= HELPER METHODS =======================
 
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

    # =========================== FILE ===========================

    def test_file_attributes_are_read_only(self):
        """
        Tests if the properties of the File object are read-only.
        The interpreter should throw an L-Value violation upon assignment attempt.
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
        The interpreter should throw an L-Value violation upon assignment attempt.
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

if __name__ == '__main__':
    unittest.main()
