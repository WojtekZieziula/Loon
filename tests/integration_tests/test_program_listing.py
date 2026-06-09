import io
import unittest
from unittest.mock import patch

from tests.integration_tests.base_test import BaseLoonTest
from lexer.stream_reader import StreamReader
from lexer.lexer import Lexer
from parser.parser import Parser
from interpreter.program_listing import print_function_listing


def _parse(code: str):
    reader = StreamReader(io.StringIO(code))
    lexer = Lexer(reader)
    return Parser(lexer).parse_program()


class TestProgramListing(unittest.TestCase):

    def _listing(self, code: str) -> str:
        program = _parse(code)
        with patch("sys.stdout", new_callable=io.StringIO) as out:
            print_function_listing("tasks.loon", program)
            return out.getvalue().strip()

    def test_header_uses_basename(self):
        ast = _parse("main() {}")
        with patch("sys.stdout", new_callable=io.StringIO) as out:
            print_function_listing("/some/path/tasks.loon", ast)
            self.assertIn("Functions defined in tasks.loon:", out.getvalue())

    def test_no_parameter_no_return(self):
        output = self._listing("main() {}")
        self.assertIn("- main()", output)

    def test_builtin_parameter_types(self):
        output = self._listing("""
        log(string msg, int level, float ratio, bool flag) {}
        main() {}
        """)
        self.assertIn("- log(string msg, int level, float ratio, bool flag)", output)

    def test_return_type_shown(self):
        output = self._listing("""
        check(int x) bool { return true; }
        main() {}
        """)
        self.assertIn("- check(int x) bool", output)

    def test_custom_type_parameter(self):
        output = self._listing("""
        enum LogLevel { INFO=0 }
        log(string msg, LogLevel level) {}
        main() {}
        """)
        self.assertIn("- log(string msg, LogLevel level)", output)

    def test_multiple_functions_listed(self):
        output = self._listing("""
        foo() {}
        bar(int x) int { return x; }
        main() {}
        """)
        self.assertIn("- foo()", output)
        self.assertIn("- bar(int x) int", output)
        self.assertIn("- main()", output)

    def test_file_type_parameter(self):
        output = self._listing("""
        process(File f) {}
        main() {}
        """)
        self.assertIn("- process(File f)", output)


if __name__ == "__main__":
    unittest.main()
