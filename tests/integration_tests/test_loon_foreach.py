import tempfile
import unittest
from pathlib import Path

from tests.integration_tests.base_test import BaseLoonTest
from interpreter.exceptions import SemanticError


class TestLoonForeach(BaseLoonTest):

    def setUp(self):
        self.test_dir = tempfile.TemporaryDirectory()
        self.base_path = Path(self.test_dir.name)
        self.base_str = str(self.base_path)
        (self.base_path / "a_file.txt").write_text("A")
        (self.base_path / "b_file.txt").write_text("B")
        (self.base_path / "c_file.txt").write_text("C")

    def tearDown(self):
        self.test_dir.cleanup()

    def test_foreach_iterates_in_alphabetical_order(self):
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}");
            foreach item in fs {{
                print(item.name);
            }}
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "a_file\nb_file\nc_file")

    def test_foreach_on_empty_fileset_does_not_execute_body(self):
        with tempfile.TemporaryDirectory() as empty:
            code = f"""
            main() {{
                fs = Fileset("{empty}");
                foreach item in fs {{
                    print("executed");
                }}
                print("done");
            }}
            """
            self.assertEqual(self.run_and_capture_output(code), "done")

    def test_foreach_non_fileset_raises_semantic_error(self):
        code = """
        main() {
            x = 10;
            foreach item in x {
                print(item);
            }
        }
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("'foreach' can only iterate over 'Fileset'", str(context.exception))

    def test_foreach_iterator_not_accessible_after_loop(self):
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}");
            foreach item in fs {{
                x = 1;
            }}
            print(item);
        }}
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("undeclared variable: 'item'", str(context.exception))

    def test_foreach_iterator_cannot_shadow_existing_variable(self):
        code = f"""
        main() {{
            item = "existing";
            fs = Fileset("{self.base_str}");
            foreach item in fs {{
                print(item.name);
            }}
        }}
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("Iterator variable 'item' conflicts with an existing identifier", str(context.exception))

    def test_foreach_modifies_outer_variable(self):
        code = f"""
        main() {{
            counter = 0;
            fs = Fileset("{self.base_str}");
            foreach item in fs {{
                counter = 5;
            }}
            print(counter);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "5")

    def test_foreach_compound_assignment_counts_elements(self):
        code = f"""
        main() {{
            counter = 0;
            fs = Fileset("{self.base_str}");
            foreach item in fs {{
                counter += 1;
            }}
            print(counter);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "3")

    def test_foreach_internal_variable_not_accessible_after_loop(self):
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}");
            foreach item in fs {{
                internal = 123;
            }}
            print(internal);
        }}
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("undeclared variable: 'internal'", str(context.exception))

    def test_foreach_property_access_on_wrong_type_raises_error(self):
        (self.base_path / "a_dir").mkdir()
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}");
            foreach item in fs {{
                print(item.size);
            }}
        }}
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
        self.assertIn("Cannot access property 'size' on type 'Directory'", str(context.exception))

    def test_foreach_is_operator_allows_safe_type_dispatch(self):
        (self.base_path / "data_folder").mkdir()
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}");
            foreach item in fs {{
                if (item is File) {{
                    print("file: ", item.name);
                }} elif (item is Directory) {{
                    print("dir: ", item.name);
                }}
            }}
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertIn("file: a_file", output)
        self.assertIn("dir: data_folder", output)

    def test_foreach_with_filter_files_allows_safe_size_access(self):
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            foreach item in fs {{
                print(item.size);
            }}
        }}
        """
        output = self.run_and_capture_output(code)
        lines = output.split("\n")
        self.assertEqual(len(lines), 3)
        self.assertTrue(all(line.isdigit() for line in lines))

    def test_break_exits_foreach(self):
        code = f"""
        main() {{
            count = 0;
            fs = Fileset("{self.base_str}");
            foreach item in fs {{
                count += 1;
                if (count == 2) {{
                    break;
                }}
            }}
            print(count);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "2")

    def test_continue_skips_rest_of_body_in_foreach(self):
        code = f"""
        main() {{
            count = 0;
            fs = Fileset("{self.base_str}");
            foreach item in fs {{
                if (item.name == "b_file") {{
                    continue;
                }}
                count += 1;
            }}
            print(count);
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "2")

    def test_return_inside_foreach_exits_function(self):
        """return inside foreach propagates out of loop and function."""
        code = f"""
        find_first_txt(Fileset fs) string {{
            foreach f in fs {{
                if (f.ext == ".txt") {{ return f.name; }}
            }}
            return "";
        }}
        main() {{
            fs = Fileset("{self.base_str}").filter_files();
            print(find_first_txt(fs));
        }}
        """
        self.assertEqual(self.run_and_capture_output(code), "a_file")


if __name__ == '__main__':
    unittest.main()
