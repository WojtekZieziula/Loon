import io
import unittest
from unittest.mock import patch

from lexer.stream_reader import StreamReader
from lexer.lexer import Lexer
from parser.parser import Parser
from interpreter.interpreter import InterpreterVisitor
from interpreter.exceptions import SemanticError


def _run(code: str, function: str = "main", args: list[str] = None):
    reader = StreamReader(io.StringIO(code))
    lexer = Lexer(reader)
    parser = Parser(lexer)
    ast = parser.parse_program()
    interpreter = InterpreterVisitor(entry_function_name=function, entry_args=args or [])
    with patch("sys.stdout", new_callable=io.StringIO) as out:
        ast.accept(interpreter)
        return out.getvalue().strip()


class TestCliArgs(unittest.TestCase):

    def test_string_arg_passed_correctly(self):
        code = 'greet(string name) { print("Hello ", name); }'
        self.assertEqual(_run(code, "greet", ["World"]), "Hello World")

    def test_int_arg_converted_from_string(self):
        code = 'double(int x) int { return x * 2; } main(int x) { print(double(x)); }'
        self.assertEqual(_run(code, "main", ["21"]), "42")

    def test_float_arg_converted_from_string(self):
        code = 'main(float x) { print(x > 3.0); }'
        self.assertEqual(_run(code, "main", ["3.14"]), "true")

    def test_bool_true_arg_converted(self):
        code = 'main(bool flag) { print(flag); }'
        self.assertEqual(_run(code, "main", ["true"]), "true")

    def test_bool_false_arg_converted(self):
        code = 'main(bool flag) { print(flag); }'
        self.assertEqual(_run(code, "main", ["false"]), "false")

    def test_optional_param_uses_default_when_not_provided(self):
        code = 'main(int x, int y = 10) { print(x + y); }'
        self.assertEqual(_run(code, "main", ["5"]), "15")

    def test_optional_param_overridden_when_provided(self):
        code = 'main(int x, int y = 10) { print(x + y); }'
        self.assertEqual(_run(code, "main", ["5", "3"]), "8")

    def test_too_many_args_raises_semantic_error(self):
        code = 'main(int x) { print(x); }'
        with self.assertRaises(SemanticError) as context:
            _run(code, "main", ["1", "2", "3"])
        self.assertIn("expects", str(context.exception))

    def test_too_few_required_args_raises_semantic_error(self):
        code = 'main(int x, int y) { print(x + y); }'
        with self.assertRaises(SemanticError) as context:
            _run(code, "main", ["1"])
        self.assertIn("missing required argument", str(context.exception))

    def test_complex_type_param_raises_semantic_error(self):
        code = 'main(File f) { print(f.path); }'
        with self.assertRaises(SemanticError) as context:
            _run(code, "main", ["/some/path"])
        self.assertIn("complex type", str(context.exception))

    def test_invalid_int_conversion_raises_semantic_error(self):
        code = 'main(int x) { print(x); }'
        with self.assertRaises(SemanticError) as context:
            _run(code, "main", ["abc"])
        self.assertIn("Cannot convert", str(context.exception))

    def test_invalid_float_conversion_raises_semantic_error(self):
        code = 'main(float x) { print(x); }'
        with self.assertRaises(SemanticError) as context:
            _run(code, "main", ["not_a_float"])
        self.assertIn("Cannot convert", str(context.exception))


if __name__ == "__main__":
    unittest.main()
