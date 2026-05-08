from dataclasses import dataclass
from typing import List

class ASTNode:
    """Base class for all AST nodes"""
    pass

class Statement(ASTNode):
    """Base class for statements"""
    pass

class Expression(ASTNode):
    """Base class for expressions"""

@dataclass
class Block(Statement):
    """Represents a block of statements enclosed in { }"""
    statements: List[Statement]

@dataclass
class WhileStatement(Statement):
    """Represents a while loop"""
    condition: Expression
    body: Block
