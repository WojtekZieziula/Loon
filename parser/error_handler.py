from lexer.tokens import Token
from config import ParserConfig
from typing import List


# dodac config

class ErrorHandler:
    def __init__(self) -> None:
        self.errors: List[str] = []
        self.limit = ParserConfig.syntax_errors_limit

    def report_syntax_error(self, token: Token, message: str) -> None:
        error_msg = f"[Syntax Error] Line {token.line}, Column {token.column}: {message}"
        self.errors.append(error_msg)

    def should_abort(self) -> bool:
        return len(self.errors) >= self.limit

    def has_errors(self) -> bool:
        return len(self.errors) > 0
    
    def print_errors(self) -> None:
        for err in self.errors:
            print(err)
