from interpreter.loon_types import LoonError  # re-export
from parser.syntax_tree import Position


class SemanticError(Exception):
    def __init__(self, message: str, position: Position = None):
        self.message = message
        self.position = position

        if position:
            super().__init__(f"[Semantic Error] Line {position.line}, Column {position.column}: {message}")
        else:
            super().__init__(f"[Semantic Error]: {message}")
