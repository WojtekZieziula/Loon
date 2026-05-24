from interpreter.loon_types import LoonError
from parser.syntax_tree import Position

class SemanticError(Exception):
    def __init__(self, message: str, position: Position = None):
        self.message = message
        self.position = position
        
        if position:
            super().__init__(f"[Semantic Error] Line {position.line}, Column {position.column}: {message}")
        else:
            super().__init__(f"[Semantic Error]: {message}")

class LoonRuntimeError(Exception):
    def __init__(self, loon_error: LoonError):
        self.loon_error = loon_error
        super().__init__(loon_error.msg)
