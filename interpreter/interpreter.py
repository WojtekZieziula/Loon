from typing import Any, Tuple

from parser.visitor import Visitor
from parser.syntax_tree import BuiltInType, Position, FunctionDeclaration

from interpreter.environment import Environment, CallContext
from interpreter.exceptions import SemanticError


_BUILTIN_TO_PYTHON: dict[BuiltInType, type] = {
    BuiltInType.INT:    int,
    BuiltInType.FLOAT:  float,
    BuiltInType.BOOL:   bool,
    BuiltInType.STRING: str,
}


class InterpreterVisitor(Visitor):
    def __init__(self, entry_function_name: str = "main"):
        self.entry_function_name = entry_function_name
        self.environment = Environment()
        self.should_return = False
        self.return_value = None
        self.current_call_position: Position = None

    def visit_BuiltInTypeNode(self, node) -> BuiltInType:
        return node.type

    def visit_CustomTypeNode(self, node) -> str:
        return node.name

    def visit_Program(self, node) -> Any:
        for func_name, func_node in node.functions.items():
            if not self.environment.try_add(func_name, func_node):
                raise SemanticError(
                    f"Redefinition of built-in function: '{func_name}'.", func_node.position
                )

        target_function_node = self.environment.get(self.entry_function_name)
        if not target_function_node:
            raise SemanticError(f"Function '{self.entry_function_name}' not found.")

        self.environment.push_call_context([])
        result = target_function_node.accept(self)
        self.environment.pop_call_context()

        return result

    def visit_FunctionDeclaration(self, node: FunctionDeclaration) -> Any:
        fun_context = self.environment.get_call_context()
        self._bind_parameters(node, fun_context)

        node.body.accept(self)


    def _bind_parameters(self, node: FunctionDeclaration, context: CallContext) -> None:
        # na razie uwzględniamy tylko BuiltInType (bez enumeratorów)
        args = context.arguments

        if len(args) > len(node.parameters):
            raise SemanticError(
                f"Function '{node.name}' expects {len(node.parameters)} argument(s), got {len(args)}.",
                self.current_call_position,
            )

        for param_node, arg_value in zip(node.parameters, args):
            param_name, expected_type = param_node.accept(self)

            python_type = _BUILTIN_TO_PYTHON.get(expected_type)
            if python_type and type(arg_value) is not python_type:
                raise SemanticError(
                    f"Type mismatch: expected '{expected_type.name.lower()}', got '{type(arg_value).__name__}'.",
                    self.current_call_position,
                )

            context.add_local_variable(param_name, arg_value)

        for param_node in node.parameters[len(args):]:
            param_name, expected_type = param_node.accept(self)

            if param_node.default_value is None:
                raise SemanticError(
                    f"Function '{node.name}': missing required argument '{param_name}'.",
                    self.current_call_position,
                )

            default_value = param_node.default_value.accept(self)

            python_type = _BUILTIN_TO_PYTHON.get(expected_type)
            if python_type and type(default_value) is not python_type:
                raise SemanticError(
                    f"Type mismatch: expected '{expected_type.name.lower()}', got '{type(default_value).__name__}'.",
                    self.current_call_position,
                )

            context.add_local_variable(param_name, default_value)

    def visit_EnumDeclaration(self, node) -> None:
        pass

    def visit_EnumItem(self, node) -> None:
        pass

    def visit_Parameter(self, node) -> Tuple[str, Any]:
        expected_type = node.type_node.accept(self)
        return node.name, expected_type

    def visit_Block(self, node) -> None:
        pass

    def visit_ElifBlock(self, node) -> None:
        pass

    def visit_CatchBlock(self, node) -> None:
        pass

    def visit_IfStatement(self, node) -> None:
        pass

    def visit_WhileStatement(self, node) -> None:
        pass

    def visit_ForeachStatement(self, node) -> None:
        pass

    def visit_TryCatchStatement(self, node) -> None:
        pass

    def visit_ReturnStatement(self, node) -> None:
        pass

    def visit_BreakStatement(self, node) -> None:
        pass

    def visit_ContinueStatement(self, node) -> None:
        pass

    def visit_ExpressionStatement(self, node) -> None:
        pass

    def visit_AssignmentExpression(self, node) -> None:
        pass

    def visit_AddAssignmentExpression(self, node) -> None:
        pass

    def visit_SubtractAssignmentExpression(self, node) -> None:
        pass

    def visit_DivideAssignmentExpression(self, node) -> None:
        pass

    def visit_OrExpression(self, node) -> None:
        pass

    def visit_AndExpression(self, node) -> None:
        pass

    def visit_EqualsExpression(self, node) -> None:
        pass

    def visit_NotEqualsExpression(self, node) -> None:
        pass

    def visit_LessThanExpression(self, node) -> None:
        pass

    def visit_LessThanOrEqualExpression(self, node) -> None:
        pass

    def visit_GreaterThanExpression(self, node) -> None:
        pass

    def visit_GreaterThanOrEqualExpression(self, node) -> None:
        pass

    def visit_IsExpression(self, node) -> None:
        pass

    def visit_AdditionExpression(self, node) -> None:
        pass

    def visit_SubtractionExpression(self, node) -> None:
        pass

    def visit_MultiplicationExpression(self, node) -> None:
        pass

    def visit_DivisionExpression(self, node) -> None:
        pass

    def visit_ArithmeticNegationExpression(self, node) -> None:
        pass

    def visit_LogicalNotExpression(self, node) -> None:
        pass

    def visit_IntLiteralExpression(self, node) -> None:
        pass

    def visit_FloatLiteralExpression(self, node) -> None:
        pass

    def visit_BoolLiteralExpression(self, node) -> None:
        pass

    def visit_StringLiteralExpression(self, node) -> None:
        pass

    def visit_CastExpression(self, node) -> None:
        pass

    def visit_IdentifierExpression(self, node) -> None:
        pass

    def visit_FunctionCallExpression(self, node) -> None:
        pass

    def visit_PropertyAccessExpression(self, node) -> None:
        pass

    def visit_MethodCallExpression(self, node) -> None:
        pass
