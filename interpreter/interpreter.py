from typing import Any, Tuple

from parser.visitor import Visitor
from parser.syntax_tree import BuiltInType, Position, FunctionDeclaration, IdentifierExpression

from interpreter.environment import Environment, CallContext
from interpreter.loon_types import LoonObject
from interpreter.exceptions import SemanticError
from interpreter.builtins import BuiltInFunctionNode, register_standard_library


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
        
    def visit_BuiltInTypeNode(self, node) -> BuiltInType:
        return node.type

    def visit_CustomTypeNode(self, node) -> str:
        return node.name

    def visit_Program(self, node) -> Any:
        register_standard_library(self.environment)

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

        fun_context.return_type = node.return_type.accept(self) if node.return_type else None

        node.body.accept(self)

        if fun_context.return_type is not None and not fun_context.should_return:
            raise SemanticError(
                f"Function '{node.name}' must return a value of type '{fun_context.return_type}'.",
                node.position,
            )

        return fun_context.return_value

    def _bind_parameters(self, node: Any, context: CallContext) -> None:
        # na razie uwzględniamy tylko BuiltInType (bez enumeratorów)
        args = context.arguments

        if len(args) > len(node.parameters):
            raise SemanticError(
                f"Function '{node.name}' expects {len(node.parameters)} argument(s), got {len(args)}.",
                context.call_position,
            )

        for param_node, arg_value in zip(node.parameters, args):
            param_name, expected_type = param_node.accept(self)
            self._verify_argument_type(expected_type, arg_value, context.call_position)
            context.add_local_variable(param_name, arg_value)

        for param_node in node.parameters[len(args):]:
            param_name, expected_type = param_node.accept(self)

            if param_node.default_value is None:
                raise SemanticError(
                    f"Function '{node.name}': missing required argument '{param_name}'.",
                    context.call_position,
                )

            default_value = param_node.default_value.accept(self)
            self._verify_argument_type(expected_type, default_value, context.call_position)
            context.add_local_variable(param_name, default_value)

    def _verify_argument_type(self, expected_type: Any, value: Any, pos: Position) -> None:
        # na razie uwzględniamy tylko typy proste BuiltInType (bez enumeratorów (str) oraz typow zlozonych File, FileSet i Directory)
        python_type = _BUILTIN_TO_PYTHON.get(expected_type)
        if python_type and type(value) is not python_type:
            raise SemanticError(
                f"Type mismatch: expected '{expected_type.name.lower()}', got '{type(value).__name__}'.",
                pos,
            )

    def visit_BuiltInFunctionNode(self, node: BuiltInFunctionNode) -> Any:
        fun_context = self.environment.get_call_context()
        if node.parameters:
            self._bind_parameters(node, fun_context)
            resolved_args = [fun_context.get_variable(param.name) for param in node.parameters]
        else:
            resolved_args = fun_context.arguments
        return node.native_callable(resolved_args)

    def visit_EnumDeclaration(self, node) -> None:
        pass

    def visit_EnumItem(self, node) -> None:
        pass

    def visit_Parameter(self, node) -> Tuple[str, Any]:
        expected_type = node.type_node.accept(self)
        return node.name, expected_type

    def visit_Block(self, node) -> None:
        context = self.environment.get_call_context()
        for stmt in node.statements:
            stmt.accept(self)
            if context.should_return:
                break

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
        context = self.environment.get_call_context()

        if node.expression is not None:
            value = node.expression.accept(self)
            if context.return_type is None:
                raise SemanticError("Cannot return a value from a void function.", node.position)
            self._verify_argument_type(context.return_type, value, context.call_position)
            context.return_value = value
        else:
            if context.return_type is not None:
                raise SemanticError(
                    f"Missing return value: expected '{context.return_type}'.", node.position
                )

        context.should_return = True

    def visit_BreakStatement(self, node) -> None:
        pass

    def visit_ContinueStatement(self, node) -> None:
        pass

    def visit_ExpressionStatement(self, node) -> None:
        node.expression.accept(self)

    def visit_AssignmentExpression(self, node) -> Any:
        if not isinstance(node.left, IdentifierExpression):
            raise SemanticError("L-Value violation: left side must be a variable.", node.position)

        value = node.right.accept(self)
        self.environment.get_call_context().add_local_variable(node.left.name, value)
        return value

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

    def visit_IntLiteralExpression(self, node) -> int:
        return node.value

    def visit_FloatLiteralExpression(self, node) -> float:
        return node.value

    def visit_BoolLiteralExpression(self, node) -> bool:
        return node.value

    def visit_StringLiteralExpression(self, node) -> str:
        return node.value

    def visit_CastExpression(self, node) -> None:
        pass

    def visit_IdentifierExpression(self, node) -> Any:
        context = self.environment.get_call_context()
        if context.has_variable(node.name):
            return context.get_variable(node.name)

        global_val = self.environment.get(node.name)
        if global_val is not None:
            return global_val

        raise SemanticError(f"Reference to an undeclared variable: '{node.name}'.", node.position)

    def visit_FunctionCallExpression(self, node) -> Any:
        target = self.environment.get(node.function_name)
        if target is None:
            raise SemanticError(f"Function '{node.function_name}' is not defined.", node.position)

        evaluated_args = [arg.accept(self) for arg in node.arguments]

        self.environment.push_call_context(evaluated_args, node.position)
        try:
            return target.accept(self)
        finally:
            self.environment.pop_call_context()

    def visit_PropertyAccessExpression(self, node) -> Any:
        obj = node.object_expr.accept(self)

        if not isinstance(obj, LoonObject):
            raise SemanticError(
                f"Type '{type(obj).__name__}' has no properties.",
                node.position,
            )

        if node.property_name not in type(obj)._PROPERTIES:
            raise SemanticError(
                f"Type '{type(obj).__name__}' has no property '{node.property_name}'.",
                node.position,
            )

        return getattr(obj, node.property_name)

    def visit_MethodCallExpression(self, node) -> Any:
        target_obj = node.object_expr.accept(self)

        if not isinstance(target_obj, LoonObject):
            raise SemanticError(
                f"Type '{type(target_obj).__name__}' has no methods.",
                node.position,
            )

        if node.method_name not in type(target_obj)._METHODS:
            raise SemanticError(
                f"Type '{type(target_obj).__name__}' has no method '{node.method_name}'.",
                node.position,
            )

        args = [arg.accept(self) for arg in node.arguments]
        return getattr(target_obj, node.method_name)(*args)
