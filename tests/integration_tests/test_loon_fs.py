import os
import tempfile
from pathlib import Path
import unittest

from tests.integration_tests.base_test import BaseLoonTest
from interpreter.exceptions import LoonRuntimeError, SemanticError

class TestLoonFileSystem(BaseLoonTest):

    # ======================= HELPER METHODS =======================
 
    def setUp(self):
        """
        Creates temporary directory structure for each test.
        Automatically cleaned up after the test finishes.
        """
        self.test_dir = tempfile.TemporaryDirectory()
        self.base_path = Path(self.test_dir.name)
        self.base_str = str(self.base_path) 

        self.file1 = self.base_path / "file1.txt"
        self.file1.write_text("Hello, World!")
        
        self.subdir = self.base_path / "subdir"
        self.subdir.mkdir()
        
        self.file2 = self.subdir / "file2.log"
        self.file2.write_text("Warning")
        
        self.symlink_path = self.base_path / "symlink.txt"
        self.symlink_path.symlink_to(self.file1)
        self.symlink_str = str(self.symlink_path)
        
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


if __name__ == '__main__':
    unittest.main()
