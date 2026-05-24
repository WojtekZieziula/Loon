import tempfile
from pathlib import Path
import unittest

from tests.integration_tests.base_test import BaseLoonTest
from interpreter.exceptions import SemanticError

class TestLoonControlFlow(BaseLoonTest):

    def setUp(self):
        """Creates a temporary directory with files for iteration tests."""
        self.test_dir = tempfile.TemporaryDirectory()
        self.base_path = Path(self.test_dir.name)
        self.base_str = str(self.base_path)

        # Tworzymy 3 pliki o nazwach, które wymuszą konkretne sortowanie alfabetyczne:
        # a_file.txt, b_file.txt, c_file.txt
        (self.base_path / "a_file.txt").write_text("A")
        (self.base_path / "b_file.txt").write_text("B")
        (self.base_path / "c_file.txt").write_text("C")

    def tearDown(self):
        self.test_dir.cleanup()

    # =========================== FOREACH LOOP ===========================

    def test_foreach_correct_usage(self):
        """
        Tests valid usage of foreach loop.
        """

        code = f"""
        main() {{
            fileset = Fileset("{self.base_str}");
            
            foreach item in fileset {{
                print(item.name); 
            }}
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "a_file\nb_file\nc_file")

    def test_foreach_semantic_error_on_non_fileset(self):
        """
        Tests that using a non-Fileset type in foreach loop raises a SemanticError. 
        """

        code = """
        main() {
            fileset = 10;
            
            foreach item in fileset {
                print(item);
            }
        }
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
            
        self.assertIn("Type mismatch: 'foreach' can only iterate over 'Fileset'", str(context.exception))

    def test_foreach_iterator_variable_cleanup(self):
        """
        Tests that iterator is properly destroyed after foreach loop finishes.
        """
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}");
            
            foreach iterator in fs {{
                x = 1;
            }}
            
            print(iterator);
        }}
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
            
        self.assertIn("Reference to an undeclared variable: 'iterator'", str(context.exception))

    def test_foreach_shadowing_protection(self):
        """
        Tests that iterator cannot shadow an existing variable. 
        """

        code = f"""
        main() {{
            item = "some_item";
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
        """
        Tests that assignment inside foreach modifies the outer variable.
        """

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
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "5")

    def test_foreach_compound_assignment_persistence(self):
        """
        Tests if counter increments correctly.
        """

        code = f"""
        main() {{
            counter = 0;
            fs = Fileset("{self.base_str}");
            
            # fileset has 3 elements
            foreach item in fs {{
                counter += 1;
            }}
            
            print(counter);
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertEqual(output, "3")

    def test_foreach_internal_variable_cleanup(self):
        """
        Tests that internal variable is destroyed after foreach loop finishes.
        """

        code = f"""
        main() {{
            fs = Fileset("{self.base_str}");
            
            foreach item in fs {{
                internal_var = 123;
            }}
            
            print(internal_var);
        }}
        """
        with self.assertRaises(SemanticError) as context:
            self.run_script(code)
            
        self.assertIn("Reference to an undeclared variable: 'internal_var'", str(context.exception))

    def test_foreach_property_access_error_on_mixed_types(self):
        """
        Tests if accessing File property on a Directory throws a SemanticError.
        """

        (self.base_path / "mixed_dir").mkdir()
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

    def test_foreach_is_operator_safe_access(self):
        """
        Tests whether 'is' operator guarantees safe property access.
        """
        (self.base_path / "data_folder").mkdir()
        
        code = f"""
        main() {{
            fs = Fileset("{self.base_str}");
            
            foreach item in fs {{
                if (item is File) {{
                    print("FILE_SIZE: ", item.size, "|"); 
                }} 
                elif (item is Directory) {{
                    print("DIR_FOUND: ", item.name, "|");
                }}
            }}
        }}
        """
        output = self.run_and_capture_output(code)
        self.assertIn("FILE_SIZE: 1|", output)
        self.assertIn("DIR_FOUND: data_folder|", output)

    @unittest.skip("Filtering methods like .filter_files() are not yet implemented")
    def test_foreach_with_filter_files(self):
        """
        TODO: Test iterating over elements strictly filtered by .filter_files().
        This guarantees safe access to .size without the 'is' operator.
        """
        pass

    # TODO: break, continue, something else???

if __name__ == '__main__':
    unittest.main()
