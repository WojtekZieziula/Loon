from enum import Enum, auto
from dataclasses import dataclass
from typing import Any, Optional


class TokenType(Enum):
    IDENTIFIER = auto()
    
    # Data types
    INT_LITERAL = auto()
    FLOAT_LITERAL = auto()
    STRING_LITERAL = auto()
    BOOL_LITERAL = auto()
    
    # Keywords
    KEYWORD = auto()
    TYPE_KEYWORD = auto()

    # Operators
    PLUS = auto()               # +
    MINUS = auto()              # -
    MUL = auto()                # *
    DIV = auto()                # /

    EQ = auto()                 # ==
    NEQ = auto()                # !=
    LESS = auto()               # <
    LESS_EQ = auto()            # <=
    GREATER = auto()            # >
    GREATER_EQ = auto()         # >=
    NOT = auto()                # !

    # Assignments
    ASSIGN = auto()             # =
    PLUS_ASSIGN = auto()        # +=
    MINUS_ASSIGN = auto()       # -=
    MUL_ASSIGN = auto()         # *=
    DIV_ASSIGN = auto()         # /=

    # Punctuation
    LPAREN = auto()             # (
    RPAREN = auto()             # )
    LBRACE = auto()             # {
    RBRACE = auto()             # }
    COMMA = auto()              # ,
    SEMICOLON = auto()          # ;
    DOT = auto()                # .

    # Others
    EOF = auto()


KEYWORDS = {
    "if", "elif", "else", "while", "foreach", 
    "in", "break", "continue", "try", "catch", 
    "return", "and", "or", "as", "is"
}


TYPE_KEYWORDS = {
    "int", "float", "bool", "string", 
    "File", "Directory", "Fileset", "Error", "Enum"
}


BOOL_KEYWORDS = {
    "true", "false"
}


@dataclass
class Token:
    type: TokenType
    value: Any
    line: int
    column: int
    offset: int

    def __repr__(self):
        return f"Token({self.type.name}, {repr(self.value)}, line={self.line}, col={self.column}, offset={self.offset})"

