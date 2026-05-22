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

    def visit_Program(self, programNode: Program) -> Any:
        # TODO: dodawanie built-inow

        # ...

        # user-declared funtions
        for func_name, func_node in programNode.functions.items():
            if not self.environment.try_add(func_name, func_node):
                raise SemanticError(f"Redefinition of built-in function: '{func_name}'")

        target_function_node = self.environment.get(self.entry_function_name)
        if not target_function_node:
            raise SemanticError(f"Function '{self.entry_function_name}' not found.")

        # entry-point call (for now without args)
        self.environment.push_call_context([])
        result = target_function_node.accept(self)
        self.environment.pop_call_context()

        return result

    def visit_FunctionDeclaration(self, node: FunctionDeclaration) -> Any:
        function_context = self.environment.get_call_context()

        # validate args count
        if len(function_context.arguments) != len(node.parameters):
            raise SemanticError(f"Expected {len(node.parameters)} arguments in '{node.name}', got {len(function_context.arguments)}.")

        # add local variables
        for param, arg_value in zip(node.parameters, function_context.arguments):
            # TODO: validate args types
            function_context.add_local_variable(param.name, arg_value)

        node.body.accept(self)

        # TODO: verify if returned expression value corresponds to function type
        return None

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
            
        evaluated_args = [arg.accept(self) for arg in node.arguments]

        self.environment.push_call_context(evaluated_args)

        result = target_function_node.accept(self)

        self.environment.pop_call_context()

        return result

