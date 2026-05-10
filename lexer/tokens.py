from enum import Enum, auto
from dataclasses import dataclass
from typing import Any, Optional


class TokenType(Enum):
    IDENTIFIER = auto()

    # Data types
    INT_LITERAL = auto()
    FLOAT_LITERAL = auto()
    STRING_LITERAL = auto()
    
    # Bool literals
    TRUE = auto()
    FALSE = auto()
    
    # Keywords
    IF = auto()
    ELIF = auto()
    ELSE = auto()
    WHILE = auto()
    FOREACH = auto()
    IN = auto()
    BREAK = auto()
    CONTINUE = auto()
    TRY = auto()
    CATCH = auto()
    RETURN = auto()
    AND = auto()
    OR = auto()
    AS = auto()
    IS = auto()
    ENUM = auto()

    # Type keywords
    INT = auto()
    FLOAT = auto()
    BOOL = auto()
    STRING = auto()
    FILE = auto()
    DIRECTORY = auto()
    FILESET = auto()
    ERROR = auto()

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
    COMMENT = auto()
    EOF = auto()


KEYWORDS = {
    "if": TokenType.IF, 
    "elif": TokenType.ELIF,
    "else": TokenType.ELSE,
    "while": TokenType.WHILE,
    "foreach": TokenType.FOREACH,
    "in": TokenType.IN,
    "break": TokenType.BREAK,
    "continue": TokenType.CONTINUE,
    "try": TokenType.TRY,
    "catch": TokenType.CATCH,
    "return": TokenType.RETURN,
    "and": TokenType.AND,
    "or": TokenType.OR,
    "as": TokenType.AS,
    "is": TokenType.IS,
    "enum": TokenType.ENUM
}


BOOL_LITERALS = {
    "true": TokenType.TRUE, 
    "false": TokenType.FALSE
}


BOOL_VALUES = {
    "true": True,
    "false": False
}


TYPE_KEYWORDS = {
    "int": TokenType.INT,
    "float": TokenType.FLOAT,
    "bool": TokenType.BOOL,
    "string": TokenType.STRING,
    "File": TokenType.FILE,
    "Directory": TokenType.DIRECTORY,
    "Fileset": TokenType.FILESET,
    "Error": TokenType.ERROR
}


PUNCTUATION = {
    '(': TokenType.LPAREN, ')': TokenType.RPAREN,
    '{': TokenType.LBRACE, '}': TokenType.RBRACE,
    ',': TokenType.COMMA,  ';': TokenType.SEMICOLON,
    '.': TokenType.DOT
}


OPERATORS = {
    '+': (TokenType.PLUS, TokenType.PLUS_ASSIGN),
    '-': (TokenType.MINUS, TokenType.MINUS_ASSIGN),
    '*': (TokenType.MUL, TokenType.MUL_ASSIGN),
    '/': (TokenType.DIV, TokenType.DIV_ASSIGN),
    '=': (TokenType.ASSIGN, TokenType.EQ),
    '<': (TokenType.LESS, TokenType.LESS_EQ),
    '>': (TokenType.GREATER, TokenType.GREATER_EQ),
    '!': (TokenType.NOT, TokenType.NEQ)
}


VALID_TYPE_TOKENS = {
    TokenType.INT, TokenType.FLOAT, TokenType.BOOL, TokenType.STRING, 
    TokenType.FILE, TokenType.DIRECTORY, TokenType.FILESET, TokenType.ERROR,
    TokenType.IDENTIFIER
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
