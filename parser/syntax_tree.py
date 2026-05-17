from dataclasses import dataclass
from typing import List, Dict, Optional, Any, TYPE_CHECKING
from abc import ABC, abstractmethod
from enum import Enum, auto

if TYPE_CHECKING:
    from parser.visitor import Visitor

@dataclass
class Position:
    line: int
    column: int
    
class BuiltInType(Enum):
    INT = auto()
    FLOAT = auto()
    BOOL = auto()
    STRING = auto()
    FILE = auto()
    DIRECTORY = auto()
    FILESET = auto()
    ERROR = auto()

# --- BASE CLASSES ---

class SyntaxNode(ABC):
    """Base class for all document tree elements."""
    
    @abstractmethod
    def accept(self, visitor: 'Visitor') -> Any:
        pass

class Statement(SyntaxNode):
    """Base class for statements"""
    pass

class Expression(SyntaxNode):
    """Base class for expressions"""
    pass

# --- TYPE NODES ---

@dataclass
class BuiltInTypeNode(SyntaxNode):
    position: Position
    type: BuiltInType
    
    def accept(self, visitor: 'Visitor') -> Any: return visitor.visit_BuiltInTypeNode(self)

@dataclass
class CustomTypeNode(SyntaxNode):
    position: Position
    name: str
    
    def accept(self, visitor: 'Visitor') -> Any: return visitor.visit_CustomTypeNode(self)

TypeNode = BuiltInTypeNode | CustomTypeNode

# --- NODE CLASSES ---

@dataclass
class Program(SyntaxNode):
    functions: Dict[str, 'FunctionDeclaration']
    enums: Dict[str, 'EnumDeclaration']
    def accept(self, visitor: 'Visitor') -> Any: return visitor.visit_Program(self)

@dataclass
class FunctionDeclaration(SyntaxNode):
    position: Position
    name: str
    return_type: Optional[TypeNode]
    parameters: List['Parameter']
    body: 'Block'

    def accept(self, visitor: 'Visitor') -> Any:
        return visitor.visit_FunctionDeclaration(self)

@dataclass
class EnumDeclaration(SyntaxNode):
    position: Position
    name: str
    items: List['EnumItem']

    def accept(self, visitor: 'Visitor') -> Any:
        return visitor.visit_EnumDeclaration(self)

@dataclass
class EnumItem(SyntaxNode):
    position: Position
    name: str
    value: Optional[int] = None

    def accept(self, visitor: 'Visitor') -> Any:
        return visitor.visit_EnumItem(self)

@dataclass
class Parameter(SyntaxNode):
    position: Position
    type_node: TypeNode
    name: str
    default_value: Optional[Expression] = None

    def accept(self, visitor: 'Visitor') -> Any:
        return visitor.visit_Parameter(self)

@dataclass
class Block(Statement):
    position: Position
    statements: List[Statement]

    def accept(self, visitor: 'Visitor') -> Any:
        return visitor.visit_Block(self)

@dataclass
class ElifBlock(SyntaxNode):
    position: Position
    condition: Expression
    body: Block

    def accept(self, visitor: 'Visitor') -> Any:
        return visitor.visit_ElifBlock(self)

@dataclass
class CatchBlock(SyntaxNode):
    position: Position
    error_name: str
    error_alias: Optional[str]
    body: Block

    def accept(self, visitor: 'Visitor') -> Any:
        return visitor.visit_CatchBlock(self)

# --- STATEMENT CLASSES ---

@dataclass
class IfStatement(Statement):
    position: Position
    condition: Expression
    body: Block
    elif_blocks: List[ElifBlock]
    else_body: Optional[Block]

    def accept(self, visitor: 'Visitor') -> Any:
        return visitor.visit_IfStatement(self)

@dataclass
class WhileStatement(Statement):
    position: Position
    condition: Expression
    body: Block

    def accept(self, visitor: 'Visitor') -> Any:
        return visitor.visit_WhileStatement(self)

@dataclass
class ForeachStatement(Statement):
    position: Position
    iterator_name: str
    collection: Expression
    body: Block

    def accept(self, visitor: 'Visitor') -> Any:
        return visitor.visit_ForeachStatement(self)

@dataclass
class TryCatchStatement(Statement):
    position: Position
    try_block: Block
    catch_blocks: List[CatchBlock]

    def accept(self, visitor: 'Visitor') -> Any:
        return visitor.visit_TryCatchStatement(self)

@dataclass
class ReturnStatement(Statement):
    position: Position
    expression: Optional[Expression]

    def accept(self, visitor: 'Visitor') -> Any:
        return visitor.visit_ReturnStatement(self)

@dataclass
class BreakStatement(Statement):
    position: Position

    def accept(self, visitor: 'Visitor') -> Any:
        return visitor.visit_BreakStatement(self)

@dataclass
class ContinueStatement(Statement):
    position: Position

    def accept(self, visitor: 'Visitor') -> Any:
        return visitor.visit_ContinueStatement(self)

@dataclass
class ExpressionStatement(Statement):
    position: Position
    expression: Expression

    def accept(self, visitor: 'Visitor') -> Any:
        return visitor.visit_ExpressionStatement(self)

# --- ASSIGNMENT EXPRESSIONS ---

@dataclass 
class AssignmentExpression(Expression):
    position: Position; left: Expression; right: Expression
    def accept(self, visitor: 'Visitor') -> Any: return visitor.visit_AssignmentExpression(self)

@dataclass 
class AddAssignmentExpression(Expression):
    position: Position; left: Expression; right: Expression
    def accept(self, visitor: 'Visitor') -> Any: return visitor.visit_AddAssignmentExpression(self)

@dataclass 
class SubtractAssignmentExpression(Expression):
    position: Position; left: Expression; right: Expression
    def accept(self, visitor: 'Visitor') -> Any: return visitor.visit_SubtractAssignmentExpression(self)

@dataclass 
class MultiplyAssignmentExpression(Expression):
    position: Position; left: Expression; right: Expression
    def accept(self, visitor: 'Visitor') -> Any: return visitor.visit_MultiplyAssignmentExpression(self)

@dataclass 
class DivideAssignmentExpression(Expression):
    position: Position; left: Expression; right: Expression
    def accept(self, visitor: 'Visitor') -> Any: return visitor.visit_DivideAssignmentExpression(self)

# --- LOGICAL EXPRESSIONS ---

@dataclass 
class OrExpression(Expression):
    position: Position; left: Expression; right: Expression
    def accept(self, visitor: 'Visitor') -> Any: return visitor.visit_OrExpression(self)

@dataclass 
class AndExpression(Expression):
    position: Position; left: Expression; right: Expression
    def accept(self, visitor: 'Visitor') -> Any: return visitor.visit_AndExpression(self)

# --- EQUALITY EXPRESSIONS ---

@dataclass 
class EqualsExpression(Expression):
    position: Position; left: Expression; right: Expression
    def accept(self, visitor: 'Visitor') -> Any: return visitor.visit_EqualsExpression(self)

@dataclass 
class NotEqualsExpression(Expression):
    position: Position; left: Expression; right: Expression
    def accept(self, visitor: 'Visitor') -> Any: return visitor.visit_NotEqualsExpression(self)

# --- RELATIONAL EXPRESSIONS ---

@dataclass 
class LessThanExpression(Expression):
    position: Position; left: Expression; right: Expression
    def accept(self, visitor: 'Visitor') -> Any: return visitor.visit_LessThanExpression(self)

@dataclass 
class LessThanOrEqualExpression(Expression):
    position: Position; left: Expression; right: Expression
    def accept(self, visitor: 'Visitor') -> Any: return visitor.visit_LessThanOrEqualExpression(self)

@dataclass 
class GreaterThanExpression(Expression):
    position: Position; left: Expression; right: Expression
    def accept(self, visitor: 'Visitor') -> Any: return visitor.visit_GreaterThanExpression(self)

@dataclass
class GreaterThanOrEqualExpression(Expression):
    position: Position; left: Expression; right: Expression
    def accept(self, visitor: 'Visitor') -> Any: return visitor.visit_GreaterThanOrEqualExpression(self)

@dataclass 
class IsExpression(Expression):
    position: Position; left: Expression; right: TypeNode
    def accept(self, visitor: 'Visitor') -> Any: return visitor.visit_IsExpression(self)

# --- ARITHMETIC EXPRESSIONS ---

@dataclass 
class AdditionExpression(Expression):
    position: Position; left: Expression; right: Expression
    def accept(self, visitor: 'Visitor') -> Any: return visitor.visit_AdditionExpression(self)

@dataclass 
class SubtractionExpression(Expression):
    position: Position; left: Expression; right: Expression
    def accept(self, visitor: 'Visitor') -> Any: return visitor.visit_SubtractionExpression(self)

@dataclass 
class MultiplicationExpression(Expression):
    position: Position; left: Expression; right: Expression
    def accept(self, visitor: 'Visitor') -> Any: return visitor.visit_MultiplicationExpression(self)

@dataclass 
class DivisionExpression(Expression):
    position: Position; left: Expression; right: Expression
    def accept(self, visitor: 'Visitor') -> Any: return visitor.visit_DivisionExpression(self)

# --- UNARY EXPRESSIONS ---

@dataclass 
class ArithmeticNegationExpression(Expression):
    position: Position; operand: Expression
    def accept(self, visitor: 'Visitor') -> Any: return visitor.visit_ArithmeticNegationExpression(self)

@dataclass 
class LogicalNotExpression(Expression):
    position: Position; operand: Expression
    def accept(self, visitor: 'Visitor') -> Any: return visitor.visit_LogicalNotExpression(self)

# --- LITERALS ---

@dataclass 
class IntLiteralExpression(Expression):
    position: Position; value: int
    def accept(self, visitor: 'Visitor') -> Any: return visitor.visit_IntLiteralExpression(self)

@dataclass 
class FloatLiteralExpression(Expression):
    position: Position; value: float
    def accept(self, visitor: 'Visitor') -> Any: return visitor.visit_FloatLiteralExpression(self)

@dataclass 
class BoolLiteralExpression(Expression):
    position: Position; value: bool
    def accept(self, visitor: 'Visitor') -> Any: return visitor.visit_BoolLiteralExpression(self)

@dataclass 
class StringLiteralExpression(Expression):
    position: Position; value: str
    def accept(self, visitor: 'Visitor') -> Any: return visitor.visit_StringLiteralExpression(self)

# --- OTHER EXPRESSIONS ---

@dataclass 
class CastExpression(Expression):
    position: Position; operand: Expression; target_type: TypeNode    
    def accept(self, visitor: 'Visitor') -> Any: return visitor.visit_CastExpression(self)

@dataclass 
class IdentifierExpression(Expression):
    position: Position; name: str
    def accept(self, visitor: 'Visitor') -> Any: return visitor.visit_IdentifierExpression(self)

@dataclass 
class FunctionCallExpression(Expression):
    position: Position; function_name: str; arguments: List[Expression]
    def accept(self, visitor: 'Visitor') -> Any: return visitor.visit_FunctionCallExpression(self)

@dataclass 
class PropertyAccessExpression(Expression):
    position: Position; object_expr: Expression; property_name: str
    def accept(self, visitor: 'Visitor') -> Any: return visitor.visit_PropertyAccessExpression(self)

@dataclass 
class MethodCallExpression(Expression):
    position: Position; object_expr: Expression; method_name: str; arguments: List[Expression]
    def accept(self, visitor: 'Visitor') -> Any: return visitor.visit_MethodCallExpression(self)
