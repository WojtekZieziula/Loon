import io
import unittest
from unittest.mock import patch

from lexer.stream_reader import StreamReader
from lexer.lexer import Lexer
from parser.parser import Parser
from parser.error_handler import ErrorHandler
from interpreter.interpreter import InterpreterVisitor

class BaseLoonTest(unittest.TestCase):
    def run_script(self, code: str) -> InterpreterVisitor:
        """
        Helper method to simulate the full pipeline of the Loon language.
        (StreamReader -> Lexer -> Parser -> Interpreter)
        """
        
        stream = io.StringIO(code)
        reader = StreamReader(stream)
        lexer = Lexer(reader)
        error_handler = ErrorHandler()
        parser = Parser(lexer, error_handler)
        
        program = parser.parse_program()
        interpreter = InterpreterVisitor(entry_function_name="main")
        program.accept(interpreter)
        
        return interpreter

    def run_and_capture_output(self, code: str) -> str:
        """Runs code and returns its output."""
        with patch('sys.stdout', new_callable=io.StringIO) as fake_out:
            self.run_script(code)
            return fake_out.getvalue().strip()
