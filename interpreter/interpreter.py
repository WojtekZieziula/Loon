from typing import Any, List, Dict

from parser.visitor import Visitor
from parser.syntax_tree import *

from interpreter.environment import Environment
from interpreter.loon_types import LoonEnum
from interpreter.exceptions import SemanticError


class IntepreterVisitor(Visitor):
    def __init__(self, entry_function_name: str = ""):
        self.entry_function_name = entry_function_name

        self.environment = Environment()

    def visit_Program(self, node: Program) -> Any:
        # tutaj bedzie dodawanie built-inow

        for func_name, func_node in node.functions.items():
            if not self.environment.try_add(func_name, func_node):
                raise SemanticError(f"Redefinition of built-in function: '{func_name}'")

        target_function_node = self.environment.get(self.entry_function_name)
        if not target_function_node:
            raise SemanticError(f"Function '{self.entry_function_name}' not found.")
        
        return target_function_node.accept(self)

    def visit_FunctionDeclaration(self, node: FunctionDeclaration) -> Any:
        return node.body.accept(self)

    def visit_Block(self, node: Block) -> Any:
        for stmt in node.statements:
            stmt.accept(self)
        
        return None

    def visit_ExpressionStatement(self, node: ExpressionStatement) -> Any:
        node.expression.accept(self)
        return None

    def visit_FunctionCallExpression(self, node: FunctionCallExpression) -> Any:
        target_function_node = self.environment.get(node.function_name)
        
        if not target_function_node:
            raise SemanticError(f"Function '{node.function_name}' is not defined.")
            
        return target_function_node.accept(self)

