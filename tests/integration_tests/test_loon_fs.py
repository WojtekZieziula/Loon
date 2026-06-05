import os
import shutil
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from tests.integration_tests.base_test import BaseLoonTest
from interpreter.exceptions import LoonError, SemanticError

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
        
    def test_fileset_sorting_methods(self):
        # TODO: Test .order_by() and .order_descending() logic, verify return of a new set
        pass
        
    def test_fileset_filtering_methods(self):
        # TODO: Test .filter_files(), .filter_dirs(), and .where() expressions with '$'
        pass
        
    def test_fileset_set_operators(self):
        # TODO: Test +, -, +=, -= for adding/removing Filesets, Files, and Directories
        pass


class TestLoonFSErrorConditions(_BaseLoonFSTest):

    def test_directory_copy_to_is_not_atomic(self):
        """
        copy_to() is not atomic: files already copied before a failure remain at the destination.
        Simulates a mid-operation disk full error by patching shutil.copytree.
        """
        dest = self.base_str + "/dest"
        Path(dest).mkdir()

        def partial_copytree(src, dst, **kwargs):
            dst_path = Path(dst)
            dst_path.mkdir(parents=True, exist_ok=True)
            first_file = next((p for p in Path(src).iterdir() if p.is_file()), None)
            if first_file:
                shutil.copy2(str(first_file), str(dst_path / first_file.name))
            raise OSError("Simulated disk full")

        code = f"""
        main() {{
            d = Directory("{self.base_str}/subdir");
            d.copy_to("{dest}");
        }}
        """
        with patch('shutil.copytree', side_effect=partial_copytree):
            with self.assertRaises(LoonError) as ctx:
                self.run_script(code)

        self.assertEqual(ctx.exception.code.item_name, "IOError")
        dest_subdir = Path(dest) / "subdir"
        self.assertTrue(dest_subdir.exists(), "Destination directory was partially created before failure.")
        copied_files = [p for p in dest_subdir.iterdir() if p.is_file()]
        self.assertEqual(len(copied_files), 1, "Exactly one file should remain at destination after partial failure.")

    def test_directory_move_to_is_not_atomic(self):
        """
        move_to() is not atomic: files moved before a failure remain at the destination,
        and the source is left in a partially modified state.
        Simulates a mid-operation failure by patching shutil.move.
        """
        dest = self.base_str + "/dest"
        Path(dest).mkdir()
        original_move = shutil.move

        def partial_move(src, dst, **kwargs):
            src_path = Path(src)
            dst_path = Path(dst)
            if src_path.is_dir():
                dst_path.mkdir(parents=True, exist_ok=True)
                first_file = next((p for p in src_path.iterdir() if p.is_file()), None)
                if first_file:
                    original_move(str(first_file), str(dst_path / first_file.name))
                raise OSError("Simulated disk full")
            return original_move(src, dst, **kwargs)

        code = f"""
        main() {{
            d = Directory("{self.base_str}/subdir");
            d.move_to("{dest}");
        }}
        """
        with patch('shutil.move', side_effect=partial_move):
            with self.assertRaises(LoonError) as ctx:
                self.run_script(code)

        self.assertEqual(ctx.exception.code.item_name, "IOError")
        dest_subdir = Path(dest) / "subdir"
        self.assertTrue(dest_subdir.exists(), "Destination directory was created before failure.")
        moved_files = [p for p in dest_subdir.iterdir() if p.is_file()]
        self.assertEqual(len(moved_files), 1, "Exactly one file should have been moved before failure.")
        self.assertTrue(self.subdir.exists(), "Source directory should still exist after partial move.")

    def test_directory_delete_is_not_atomic(self):
        """
        delete() is not atomic: files deleted before a failure do not reappear.
        Simulates a mid-operation failure by patching shutil.rmtree.
        """
        def partial_rmtree(path, **kwargs):
            path_obj = Path(path)
            first_file = next((p for p in path_obj.rglob("*") if p.is_file()), None)
            if first_file:
                first_file.unlink()
            raise OSError("Simulated I/O error")

        total_files_before = sum(1 for p in self.subdir.rglob("*") if p.is_file())

        code = f"""
        main() {{
            d = Directory("{self.base_str}/subdir");
            d.delete(true);
        }}
        """
        with patch('shutil.rmtree', side_effect=partial_rmtree):
            with self.assertRaises(LoonError) as ctx:
                self.run_script(code)

        self.assertEqual(ctx.exception.code.item_name, "IOError")
        self.assertTrue(self.subdir.exists(), "Source directory should still exist after partial delete.")
        remaining_files = sum(1 for p in self.subdir.rglob("*") if p.is_file())
        self.assertLess(remaining_files, total_files_before, "Some files should have been deleted before failure.")

    # --- permission errors: File ---

    @unittest.skipIf(os.getuid() == 0, "Cannot test permissions as root.")
    def test_file_create_fails_on_permission_denied(self):
        """create() raises PermissionError when the parent directory is not writable."""
        protected = self.base_path / "protected"
        protected.mkdir()
        os.chmod(str(protected), 0o555)
        try:
            code = f"""
            main() {{
                f = File("{protected}/new.txt");
                f.create();
            }}
            """
            with self.assertRaises(LoonError) as ctx:
                self.run_script(code)
            self.assertEqual(ctx.exception.code.item_name, "PermissionError")
        finally:
            os.chmod(str(protected), 0o755)

    @unittest.skipIf(os.getuid() == 0, "Cannot test permissions as root.")
    def test_file_copy_to_fails_on_permission_denied(self):
        """copy_to() raises PermissionError when the destination directory is not writable."""
        readonly_dest = self.base_path / "readonly_dest"
        readonly_dest.mkdir()
        os.chmod(str(readonly_dest), 0o555)
        try:
            code = f"""
            main() {{
                f = File("{self.base_str}/file1.txt");
                f.copy_to("{readonly_dest}");
            }}
            """
            with self.assertRaises(LoonError) as ctx:
                self.run_script(code)
            self.assertEqual(ctx.exception.code.item_name, "PermissionError")
        finally:
            os.chmod(str(readonly_dest), 0o755)

    @unittest.skipIf(os.getuid() == 0, "Cannot test permissions as root.")
    def test_file_move_to_fails_on_permission_denied(self):
        """move_to() raises PermissionError when the destination directory is not writable."""
        readonly_dest = self.base_path / "readonly_dest"
        readonly_dest.mkdir()
        os.chmod(str(readonly_dest), 0o555)
        try:
            code = f"""
            main() {{
                f = File("{self.base_str}/file1.txt");
                f.move_to("{readonly_dest}");
            }}
            """
            with self.assertRaises(LoonError) as ctx:
                self.run_script(code)
            self.assertEqual(ctx.exception.code.item_name, "PermissionError")
        finally:
            os.chmod(str(readonly_dest), 0o755)

    @unittest.skipIf(os.getuid() == 0, "Cannot test permissions as root.")
    def test_file_rename_fails_on_permission_denied(self):
        """rename() raises PermissionError when the parent directory is not writable."""
        protected = self.base_path / "protected"
        protected.mkdir()
        target = protected / "target.txt"
        target.write_text("content")
        os.chmod(str(protected), 0o555)
        try:
            code = f"""
            main() {{
                f = File("{target}");
                f.rename("renamed.txt");
            }}
            """
            with self.assertRaises(LoonError) as ctx:
                self.run_script(code)
            self.assertEqual(ctx.exception.code.item_name, "PermissionError")
        finally:
            os.chmod(str(protected), 0o755)

    @unittest.skipIf(os.getuid() == 0, "Cannot test permissions as root.")
    def test_file_delete_fails_on_permission_denied(self):
        """delete() raises PermissionError when the parent directory is not writable."""
        protected = self.base_path / "protected"
        protected.mkdir()
        target = protected / "target.txt"
        target.write_text("content")
        os.chmod(str(protected), 0o555)
        try:
            code = f"""
            main() {{
                f = File("{target}");
                f.delete(true);
            }}
            """
            with self.assertRaises(LoonError) as ctx:
                self.run_script(code)
            self.assertEqual(ctx.exception.code.item_name, "PermissionError")
        finally:
            os.chmod(str(protected), 0o755)

    # --- permission errors: Directory ---

    @unittest.skipIf(os.getuid() == 0, "Cannot test permissions as root.")
    def test_directory_create_fails_on_permission_denied(self):
        """Directory.create() raises PermissionError when the parent directory is not writable."""
        protected = self.base_path / "protected"
        protected.mkdir()
        os.chmod(str(protected), 0o555)
        try:
            code = f"""
            main() {{
                d = Directory("{protected}/new_dir");
                d.create();
            }}
            """
            with self.assertRaises(LoonError) as ctx:
                self.run_script(code)
            self.assertEqual(ctx.exception.code.item_name, "PermissionError")
        finally:
            os.chmod(str(protected), 0o755)

    @unittest.skipIf(os.getuid() == 0, "Cannot test permissions as root.")
    def test_directory_copy_to_fails_on_permission_denied(self):
        """Directory.copy_to() raises PermissionError when the destination is not writable."""
        readonly_dest = self.base_path / "readonly_dest"
        readonly_dest.mkdir()
        os.chmod(str(readonly_dest), 0o555)
        try:
            code = f"""
            main() {{
                d = Directory("{self.base_str}/subdir");
                d.copy_to("{readonly_dest}");
            }}
            """
            with self.assertRaises(LoonError) as ctx:
                self.run_script(code)
            self.assertEqual(ctx.exception.code.item_name, "PermissionError")
        finally:
            os.chmod(str(readonly_dest), 0o755)

    @unittest.skipIf(os.getuid() == 0, "Cannot test permissions as root.")
    def test_directory_move_to_fails_on_permission_denied(self):
        """Directory.move_to() raises PermissionError when the destination is not writable."""
        readonly_dest = self.base_path / "readonly_dest"
        readonly_dest.mkdir()
        os.chmod(str(readonly_dest), 0o555)
        try:
            code = f"""
            main() {{
                d = Directory("{self.base_str}/subdir");
                d.move_to("{readonly_dest}");
            }}
            """
            with self.assertRaises(LoonError) as ctx:
                self.run_script(code)
            self.assertEqual(ctx.exception.code.item_name, "PermissionError")
        finally:
            os.chmod(str(readonly_dest), 0o755)

    @unittest.skipIf(os.getuid() == 0, "Cannot test permissions as root.")
    def test_directory_rename_fails_on_permission_denied(self):
        """Directory.rename() raises PermissionError when the parent directory is not writable."""
        protected = self.base_path / "protected"
        protected.mkdir()
        target_dir = protected / "target_dir"
        target_dir.mkdir()
        os.chmod(str(protected), 0o555)
        try:
            code = f"""
            main() {{
                d = Directory("{target_dir}");
                d.rename("renamed_dir");
            }}
            """
            with self.assertRaises(LoonError) as ctx:
                self.run_script(code)
            self.assertEqual(ctx.exception.code.item_name, "PermissionError")
        finally:
            os.chmod(str(protected), 0o755)

    @unittest.skipIf(os.getuid() == 0, "Cannot test permissions as root.")
    def test_directory_delete_fails_on_permission_denied(self):
        """Directory.delete() raises PermissionError when the parent directory is not writable."""
        protected = self.base_path / "protected"
        protected.mkdir()
        target_dir = protected / "target_dir"
        target_dir.mkdir()
        os.chmod(str(protected), 0o555)
        try:
            code = f"""
            main() {{
                d = Directory("{target_dir}");
                d.delete(true);
            }}
            """
            with self.assertRaises(LoonError) as ctx:
                self.run_script(code)
            self.assertEqual(ctx.exception.code.item_name, "PermissionError")
        finally:
            os.chmod(str(protected), 0o755)

if __name__ == '__main__':
    unittest.main()
    