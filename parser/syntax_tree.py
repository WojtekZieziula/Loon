from dataclasses import dataclass
from typing import List, Dict, Optional
from abc import ABC

@dataclass
class Position:
    line: int
    column: int

# --- BASE CLASSES ---

class SyntaxNode(ABC):
    pass

class Statement(SyntaxNode):
    pass

class Expression(SyntaxNode):
    pass

# --- NODE CLASSES ---

@dataclass
class Program(SyntaxNode):
    functions: Dict[str, 'FunctionDeclaration']
    enums: Dict[str, 'EnumDeclaration']

@dataclass
class FunctionDeclaration(SyntaxNode):
    position: Position
    name: str
    return_type: Optional[str]
    parameters: List['Parameter']
    body: 'Block'

@dataclass
class EnumDeclaration(SyntaxNode):
    position: Position
    name: str
    items: List['EnumItem']

@dataclass
class EnumItem(SyntaxNode):
    position: Position
    name: str
    value: Optional[int] = None

@dataclass
class Parameter(SyntaxNode):
    position: Position
    type_name: str
    name: str
    default_value: Optional[Expression] = None

@dataclass
class Block(Statement):
    position: Position
    statements: List[Statement]
