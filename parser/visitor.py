from abc import ABC, abstractmethod
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
    from syntax_tree import *

class Visitor(ABC):
    def visit(self, node: 'SyntaxNode') -> Any:
        """
        Main entry point. Delegates the processing to the specific
        accept() method of the provided node.
        """
        if node is None:
            return None
        return node.accept(self)

    @abstractmethod
    def visit_BuiltInTypeNode(self, node: 'BuiltInTypeNode') -> Any: pass
    
    @abstractmethod
    def visit_CustomTypeNode(self, node: 'CustomTypeNode') -> Any: pass

    @abstractmethod
    def visit_Program(self, node: 'Program') -> Any: pass

    @abstractmethod
    def visit_FunctionDeclaration(self, node: 'FunctionDeclaration') -> Any: pass
    
    @abstractmethod
    def visit_EnumDeclaration(self, node: 'EnumDeclaration') -> Any: pass
    
    @abstractmethod
    def visit_EnumItem(self, node: 'EnumItem') -> Any: pass
    
    @abstractmethod
    def visit_Parameter(self, node: 'Parameter') -> Any: pass
    
    @abstractmethod
    def visit_Block(self, node: 'Block') -> Any: pass
    
    @abstractmethod
    def visit_ElifBlock(self, node: 'ElifBlock') -> Any: pass
    
    @abstractmethod
    def visit_CatchBlock(self, node: 'CatchBlock') -> Any: pass

    # --- STATEMENTS ---

    @abstractmethod
    def visit_IfStatement(self, node: 'IfStatement') -> Any: pass
    
    @abstractmethod
    def visit_WhileStatement(self, node: 'WhileStatement') -> Any: pass
    
    @abstractmethod
    def visit_ForeachStatement(self, node: 'ForeachStatement') -> Any: pass
    
    @abstractmethod
    def visit_TryCatchStatement(self, node: 'TryCatchStatement') -> Any: pass
    
    @abstractmethod
    def visit_ReturnStatement(self, node: 'ReturnStatement') -> Any: pass
    
    @abstractmethod
    def visit_BreakStatement(self, node: 'BreakStatement') -> Any: pass
    
    @abstractmethod
    def visit_ContinueStatement(self, node: 'ContinueStatement') -> Any: pass
    
    @abstractmethod
    def visit_ExpressionStatement(self, node: 'ExpressionStatement') -> Any: pass

    # --- ASSIGNMENT EXPRESSIONS ---
    
    @abstractmethod
    def visit_AssignmentExpression(self, node: 'AssignmentExpression') -> Any: pass
    
    @abstractmethod
    def visit_AddAssignmentExpression(self, node: 'AddAssignmentExpression') -> Any: pass
    
    @abstractmethod
    def visit_SubtractAssignmentExpression(self, node: 'SubtractAssignmentExpression') -> Any: pass
    
    @abstractmethod
    def visit_MultiplyAssignmentExpression(self, node: 'MultiplyAssignmentExpression') -> Any: pass
    
    @abstractmethod
    def visit_DivideAssignmentExpression(self, node: 'DivideAssignmentExpression') -> Any: pass

    # --- LOGICAL AND EQUALITY EXPRESSIONS ---
    
    @abstractmethod
    def visit_OrExpression(self, node: 'OrExpression') -> Any: pass
    
    @abstractmethod
    def visit_AndExpression(self, node: 'AndExpression') -> Any: pass
    
    @abstractmethod
    def visit_EqualsExpression(self, node: 'EqualsExpression') -> Any: pass
    
    @abstractmethod
    def visit_NotEqualsExpression(self, node: 'NotEqualsExpression') -> Any: pass

    # --- RELATIONAL EXPRESSIONS ---
    
    @abstractmethod
    def visit_LessThanExpression(self, node: 'LessThanExpression') -> Any: pass
    
    @abstractmethod
    def visit_LessThanOrEqualExpression(self, node: 'LessThanOrEqualExpression') -> Any: pass
    
    @abstractmethod
    def visit_GreaterThanExpression(self, node: 'GreaterThanExpression') -> Any: pass
    
    @abstractmethod
    def visit_GreaterThanOrEqualExpression(self, node: 'GreaterThanOrEqualExpression') -> Any: pass
    
    @abstractmethod
    def visit_IsExpression(self, node: 'IsExpression') -> Any: pass

    # --- ARITHMETIC AND UNARY EXPRESSIONS ---
    
    @abstractmethod
    def visit_AdditionExpression(self, node: 'AdditionExpression') -> Any: pass
    
    @abstractmethod
    def visit_SubtractionExpression(self, node: 'SubtractionExpression') -> Any: pass
    
    @abstractmethod
    def visit_MultiplicationExpression(self, node: 'MultiplicationExpression') -> Any: pass
    
    @abstractmethod
    def visit_DivisionExpression(self, node: 'DivisionExpression') -> Any: pass
    
    @abstractmethod
    def visit_ArithmeticNegationExpression(self, node: 'ArithmeticNegationExpression') -> Any: pass
    
    @abstractmethod
    def visit_LogicalNotExpression(self, node: 'LogicalNotExpression') -> Any: pass

    # --- LITERALS ---

    @abstractmethod
    def visit_IntLiteralExpression(self, node: 'IntLiteralExpression') -> Any: pass
    
    @abstractmethod
    def visit_FloatLiteralExpression(self, node: 'FloatLiteralExpression') -> Any: pass
    
    @abstractmethod
    def visit_BoolLiteralExpression(self, node: 'BoolLiteralExpression') -> Any: pass
    
    @abstractmethod
    def visit_StringLiteralExpression(self, node: 'StringLiteralExpression') -> Any: pass

    # --- OTHER EXPRESSIONS ---
    
    @abstractmethod
    def visit_CastExpression(self, node: 'CastExpression') -> Any: pass
    
    @abstractmethod
    def visit_IdentifierExpression(self, node: 'IdentifierExpression') -> Any: pass
    
    @abstractmethod
    def visit_FunctionCallExpression(self, node: 'FunctionCallExpression') -> Any: pass
    
    @abstractmethod
    def visit_PropertyAccessExpression(self, node: 'PropertyAccessExpression') -> Any: pass
    
    @abstractmethod
    def visit_MethodCallExpression(self, node: 'MethodCallExpression') -> Any: pass
    