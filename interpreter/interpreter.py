from contextlib import contextmanager
from functools import partial
from typing import Any, Generator, NoReturn
from enum import Enum, auto

from parser.visitor import Visitor
from parser.syntax_tree import BuiltInType, Position, FunctionDeclaration, IdentifierExpression

from interpreter.environment import Environment
from interpreter.operator_evaluator import (
    add, subtract, multiply, divide, negate, evaluate_equality,
    less_than, less_than_or_equal, greater_than, greater_than_or_equal,
)
from interpreter.type_system import type_of, type_name, matches_type, require_type, implicit_bool, cast
from interpreter.loon_types import LoonObject, LoonEnum, LoonEnumItem, LoonError
from interpreter.exceptions import SemanticError
from interpreter.builtins import BuiltInFunctionNode, register_standard_library, PROTECTED_BUILTIN_NAMES


_CLI_CONVERTERS: dict[BuiltInType, callable] = {
    BuiltInType.STRING: str,
    BuiltInType.INT:    int,
    BuiltInType.FLOAT:  float,
    BuiltInType.BOOL:   lambda v: v == "true",
}


class _LoopSignal(Enum):
    PROCEED  = auto()
    BREAK    = auto()
    CONTINUE = auto()


class InterpreterVisitor(Visitor):
    def __init__(self, entry_function_name: str = "main", entry_args: list[str] = None, environment: Environment = None):
        self.entry_function_name = entry_function_name
        self.entry_args = entry_args or []
        self.environment = environment or Environment()
        self._caught_error = None

    @contextmanager
    def _runtime_errors(self, pos: Position) -> Generator:
        try:
            yield
        except PermissionError as e:
            self._raise_runtime_error("PermissionError", str(e), pos)
        except OSError as e:
            self._raise_runtime_error("IOError", str(e), pos)
        except (OverflowError, ZeroDivisionError) as e:
            self._raise_runtime_error("ArithmeticError", str(e), pos)
        except RecursionError as e:
            self._raise_runtime_error("LimitExceeded", str(e), pos)
        except ValueError as e:
            self._raise_runtime_error("ValueError", str(e), pos)
        except TypeError as e:
            raise SemanticError(str(e), pos)
        except (LoonError, SemanticError):
            raise
        except Exception as e:
            self._raise_runtime_error("UnknownError", str(e), pos)

    def _raise_runtime_error(self, code_name: str, msg: str, pos: Position = None) -> NoReturn:
        code_item = self.environment.get(code_name)
        source = f"Line {pos.line}" if pos else ""
        raise LoonError(code_item, msg, source)

    def visit_Program(self, node) -> Any:
        register_standard_library(self.environment)

        for enum_name, enum_node in node.enums.items():
            if not self.environment.try_add(enum_name, enum_node.accept(self)):
                raise SemanticError(
                    f"Redefinition of built-in identifier: '{enum_name}'.", enum_node.position
                )

        for func_name, func_node in node.functions.items():
            if not self.environment.try_add(func_name, func_node):
                raise SemanticError(
                    f"Redefinition of built-in identifier: '{func_name}'.", func_node.position
                )
            self._validate_parameter_order(func_node)

        target_function_node = self.environment.get(self.entry_function_name)
        if target_function_node is None:
            raise SemanticError(f"Function '{self.entry_function_name}' not found.")

        self.environment.push_call_context(
            self._convert_cli_args(target_function_node, self.entry_args)
        )
        try:
            return target_function_node.accept(self)
        finally:
            self.environment.pop_call_context()

    def _validate_parameter_order(self, func_node) -> None:
        seen_default = False
        for param in func_node.parameters:
            if param.default_value is not None:
                seen_default = True
            elif seen_default:
                raise SemanticError(
                    f"Required parameter '{param.name}' cannot follow an optional parameter.",
                    param.position,
                )

    def _convert_cli_args(self, func_node: FunctionDeclaration, raw_args: list[str]) -> list:
        if len(raw_args) > len(func_node.parameters):
            raise SemanticError(
                f"Function '{func_node.name}' expects {len(func_node.parameters)} argument(s), got {len(raw_args)}."
            )
        converted = []
        for raw, param_node in zip(raw_args, func_node.parameters):
            param_type = param_node.type_node.accept(self)
            converter = _CLI_CONVERTERS.get(param_type)
            if converter is None:
                raise SemanticError(
                    f"Parameter '{param_node.name}' has a complex type and cannot be passed from the command line."
                )
            try:
                converted.append(converter(raw))
            except (ValueError, TypeError):
                raise SemanticError(
                    f"Cannot convert '{raw}' to '{type_name(param_type)}' for parameter '{param_node.name}'."
                )
        return converted

    def visit_BuiltInTypeNode(self, node) -> Any:
        return node.type

    def visit_CustomTypeNode(self, node) -> str:
        return node.name

    def visit_EnumDeclaration(self, node) -> LoonEnum:
        loon_enum = LoonEnum(node.name)
        for item_node in node.items:
            item_name, item_value = item_node.accept(self)
            loon_enum.add_item(item_name, item_value)
        return loon_enum

    def visit_EnumItem(self, node) -> tuple[str, int]:
        return node.name, node.value

    def visit_FunctionDeclaration(self, node: FunctionDeclaration) -> Any:
        fun_context = self.environment.get_call_context()
        self._bind_parameters(node, fun_context)

        fun_context.return_type = node.return_type.accept(self) if node.return_type else None

        node.body.accept(self)

        if fun_context.return_type is not None and not fun_context.should_return:
            raise SemanticError(
                f"Function '{node.name}' must return a value of type '{type_name(fun_context.return_type)}'.",
                node.position,
            )

        return fun_context.return_value

    def _bind_parameters(self, node: Any, context) -> None:
        args = context.arguments
        if len(args) > len(node.parameters):
            raise SemanticError(
                f"Function '{node.name}' expects {len(node.parameters)} argument(s), got {len(args)}.",
                context.call_position,
            )
        for param_node, value in zip(node.parameters, args):
            self._bind_param(param_node, value, context)
        for param_node in node.parameters[len(args):]:
            if param_node.default_value is None:
                raise SemanticError(
                    f"Function '{node.name}': missing required argument '{param_node.name}'.",
                    context.call_position,
                )
            self._bind_param(param_node, param_node.default_value.accept(self), context)

    def _bind_param(self, param_node: Any, value: Any, context) -> None:
        param_name, expected_type = param_node.accept(self)
        require_type(expected_type, value, context.call_position)
        context.add_local_variable(param_name, value)

    def visit_Parameter(self, node) -> tuple:
        return node.name, node.type_node.accept(self)

    def visit_BuiltInFunctionNode(self, node: BuiltInFunctionNode) -> Any:
        fun_context = self.environment.get_call_context()
        if node.parameters:
            self._bind_parameters(node, fun_context)
            resolved_args = [fun_context.get_variable(param.name) for param in node.parameters]
        else:
            resolved_args = fun_context.arguments
        with self._runtime_errors(fun_context.call_position):
            return node.native_callable(*resolved_args)

    def visit_Block(self, node) -> None:
        context = self.environment.get_call_context()
        vars_before = context.get_variable_names()
        try:
            for stmt in node.statements:
                stmt.accept(self)
                if context.should_return or context.should_break or context.should_continue:
                    break
        finally:
            for var in (context.get_variable_names() - vars_before):
                context.remove_variable(var)

    def visit_IfStatement(self, node) -> None:
        if implicit_bool(node.condition.accept(self), node.position):
            node.body.accept(self)
            return
        for elif_block in node.elif_blocks:
            if elif_block.accept(self):
                return
        if node.else_body is not None:
            node.else_body.accept(self)

    def visit_ElifBlock(self, node) -> bool:
        if implicit_bool(node.condition.accept(self), node.position):
            node.body.accept(self)
            return True
        return False

    def visit_WhileStatement(self, node) -> None:
        context = self.environment.get_call_context()
        context.loop_depth += 1
        try:
            while implicit_bool(node.condition.accept(self), node.position):
                node.body.accept(self)
                signal = self._check_loop_flags(context)
                if signal == _LoopSignal.BREAK:
                    break
                if signal == _LoopSignal.CONTINUE:
                    continue
        finally:
            context.loop_depth -= 1

    def visit_ForeachStatement(self, node) -> None:
        collection = node.collection.accept(self)
        require_type(
            BuiltInType.FILESET, collection, node.position,
            f"Type mismatch: 'foreach' can only iterate over 'Fileset', "
            f"got '{type_name(type_of(collection))}'.",
        )

        context = self.environment.get_call_context()
        if context.has_variable(node.iterator_name):
            raise SemanticError(
                f"Iterator variable '{node.iterator_name}' conflicts with an existing identifier.",
                node.position,
            )

        context.loop_depth += 1
        try:
            for element in collection:
                context.add_local_variable(node.iterator_name, element)
                node.body.accept(self)
                signal = self._check_loop_flags(context)
                if signal == _LoopSignal.BREAK:
                    break
                if signal == _LoopSignal.CONTINUE:
                    continue
        finally:
            context.loop_depth -= 1
            context.remove_variable(node.iterator_name)

    def _check_loop_flags(self, context) -> _LoopSignal:
        if context.should_return:
            return _LoopSignal.BREAK
        if context.should_break:
            context.should_break = False
            return _LoopSignal.BREAK
        if context.should_continue:
            context.should_continue = False
            return _LoopSignal.CONTINUE
        return _LoopSignal.PROCEED

    def visit_BreakStatement(self, node) -> None:
        context = self.environment.get_call_context()
        if context.loop_depth == 0:
            raise SemanticError("'break' statement must be inside a loop.", node.position)
        context.should_break = True

    def visit_ContinueStatement(self, node) -> None:
        context = self.environment.get_call_context()
        if context.loop_depth == 0:
            raise SemanticError("'continue' statement must be inside a loop.", node.position)
        context.should_continue = True

    def visit_ReturnStatement(self, node) -> None:
        context = self.environment.get_call_context()
        if node.expression is not None:
            value = node.expression.accept(self)
            if context.return_type is None:
                raise SemanticError("Cannot return a value from a void function.", node.position)
            require_type(context.return_type, value, node.position)
            context.return_value = value
        elif context.return_type is not None:
            raise SemanticError(
                f"Missing return value: expected '{type_name(context.return_type)}'.", node.position
            )
        context.should_return = True

    def visit_TryCatchStatement(self, node) -> None:
        self._validate_catch_blocks(node)
        try:
            node.try_block.accept(self)
        except LoonError as e:
            self._caught_error = e
            for catch_block in node.catch_blocks:
                if catch_block.accept(self):
                    return
            raise

    def _validate_catch_blocks(self, node) -> None:
        names = {catch_block.error_name for catch_block in node.catch_blocks}
        if len(names) > 1:
            raise SemanticError(
                f"All 'catch' blocks in the same 'try' must use the same variable name, "
                f"got: {', '.join(sorted(names))}.",
                node.position,
            )
        seen_aliases = set()
        for i, catch_block in enumerate(node.catch_blocks):
            if catch_block.error_alias is None:
                if i < len(node.catch_blocks) - 1:
                    raise SemanticError(
                        "A fallback 'catch' block (without '==') must be the last catch block.",
                        catch_block.position,
                    )
            else:
                error_enum = self.environment.get("Error")
                if catch_block.error_alias not in error_enum.items:
                    raise SemanticError(
                        f"'{catch_block.error_alias}' is not a built-in error code.",
                        catch_block.position,
                    )
                if catch_block.error_alias in seen_aliases:
                    raise SemanticError(
                        f"Duplicate error code '{catch_block.error_alias}' in 'catch' blocks.",
                        node.position,
                    )
                seen_aliases.add(catch_block.error_alias)

    def visit_CatchBlock(self, node) -> bool:
        loon_error = self._caught_error
        if node.error_alias is not None and loon_error.code.item_name != node.error_alias:
            return False
        context = self.environment.get_call_context()
        context.add_local_variable(node.error_name, loon_error)
        try:
            node.body.accept(self)
        finally:
            context.remove_variable(node.error_name)
        return True

    def visit_ExpressionStatement(self, node) -> None:
        node.expression.accept(self)

    def visit_AssignmentExpression(self, node) -> Any:
        value = node.right.accept(self)
        if value is None:
            raise SemanticError(
                "Cannot assign result of a void method or function to a variable.", node.position
            )
        return self._assign_variable(node, value)

    def _assign_variable(self, node, value: Any) -> Any:
        if not isinstance(node.left, IdentifierExpression):
            raise SemanticError("L-Value violation: left side must be a variable.", node.position)
        if node.left.name in PROTECTED_BUILTIN_NAMES:
            raise SemanticError(
                f"Cannot assign to built-in identifier '{node.left.name}'.", node.position
            )
        if self.environment.get(node.left.name) is not None:
            raise SemanticError(
                f"Cannot assign to '{node.left.name}': name is already used by a function or enum.", node.position
            )
        context = self.environment.get_call_context()
        existing = context.get_variable(node.left.name)
        if existing is not None:
            require_type(
                type_of(existing), value, node.position,
                f"Type mismatch: cannot assign '{type_name(type_of(value))}' "
                f"to variable '{node.left.name}' of type '{type_name(type_of(existing))}'.",
            )
        context.add_local_variable(node.left.name, value)
        return value

    def visit_AddAssignmentExpression(self, node) -> Any:
        with self._runtime_errors(node.position):
            left, right = node.left.accept(self), node.right.accept(self)
            return self._assign_variable(node, add(left, right, node.position))

    def visit_SubtractAssignmentExpression(self, node) -> Any:
        with self._runtime_errors(node.position):
            left, right = node.left.accept(self), node.right.accept(self)
            return self._assign_variable(node, subtract(left, right, node.position))

    def visit_MultiplyAssignmentExpression(self, node) -> Any:
        with self._runtime_errors(node.position):
            left, right = node.left.accept(self), node.right.accept(self)
            return self._assign_variable(node, multiply(left, right, node.position))

    def visit_DivideAssignmentExpression(self, node) -> Any:
        with self._runtime_errors(node.position):
            left, right = node.left.accept(self), node.right.accept(self)
            return self._assign_variable(node, divide(left, right, node.position))

    def visit_AdditionExpression(self, node) -> Any:
        with self._runtime_errors(node.position):
            return add(node.left.accept(self), node.right.accept(self), node.position)

    def visit_SubtractionExpression(self, node) -> Any:
        with self._runtime_errors(node.position):
            return subtract(node.left.accept(self), node.right.accept(self), node.position)

    def visit_MultiplicationExpression(self, node) -> Any:
        with self._runtime_errors(node.position):
            return multiply(node.left.accept(self), node.right.accept(self), node.position)

    def visit_DivisionExpression(self, node) -> Any:
        with self._runtime_errors(node.position):
            return divide(node.left.accept(self), node.right.accept(self), node.position)

    def visit_LessThanExpression(self, node) -> bool:
        return less_than(node.left.accept(self), node.right.accept(self), node.position)

    def visit_LessThanOrEqualExpression(self, node) -> bool:
        return less_than_or_equal(node.left.accept(self), node.right.accept(self), node.position)

    def visit_GreaterThanExpression(self, node) -> bool:
        return greater_than(node.left.accept(self), node.right.accept(self), node.position)

    def visit_GreaterThanOrEqualExpression(self, node) -> bool:
        return greater_than_or_equal(node.left.accept(self), node.right.accept(self), node.position)

    def visit_OrExpression(self, node) -> bool:
        return (
            implicit_bool(node.left.accept(self), node.position)
            or implicit_bool(node.right.accept(self), node.position)
        )

    def visit_AndExpression(self, node) -> bool:
        return (
            implicit_bool(node.left.accept(self), node.position)
            and implicit_bool(node.right.accept(self), node.position)
        )

    def visit_EqualsExpression(self, node) -> bool:
        return evaluate_equality(node.left.accept(self), node.right.accept(self), node.position)

    def visit_NotEqualsExpression(self, node) -> bool:
        return not evaluate_equality(node.left.accept(self), node.right.accept(self), node.position)

    def visit_IsExpression(self, node) -> bool:
        return matches_type(node.left.accept(self), node.right.accept(self))

    def visit_ArithmeticNegationExpression(self, node) -> Any:
        with self._runtime_errors(node.position):
            return negate(node.operand.accept(self), node.position)

    def visit_LogicalNotExpression(self, node) -> bool:
        return not implicit_bool(node.operand.accept(self), node.position)

    def visit_IntLiteralExpression(self, node) -> int:
        return node.value

    def visit_FloatLiteralExpression(self, node) -> float:
        return node.value

    def visit_BoolLiteralExpression(self, node) -> bool:
        return node.value

    def visit_StringLiteralExpression(self, node) -> str:
        return node.value

    def visit_CastExpression(self, node) -> Any:
        with self._runtime_errors(node.position):
            return cast(node.operand.accept(self), node.target_type.accept(self), node.position)

    def visit_IdentifierExpression(self, node) -> Any:
        context = self.environment.get_call_context()
        variable = context.get_variable(node.name)
        if variable is not None:
            return variable
        if node.name == '$':
            raise SemanticError(
                "'$' can only be used inside a dollar expression (where, each, order_ascending, order_descending).",
                node.position,
            )
        global_val = self.environment.get(node.name)
        if global_val is not None:
            return global_val
        raise SemanticError(f"Reference to an undeclared variable: '{node.name}'.", node.position)

    def visit_FunctionCallExpression(self, node) -> Any:
        target = self.environment.get(node.function_name)
        if target is None:
            raise SemanticError(f"Function '{node.function_name}' is not defined.", node.position)
        evaluated_args = [arg.accept(self) for arg in node.arguments]
        with self._runtime_errors(node.position):
            self.environment.push_call_context(evaluated_args, node.position)
            try:
                return target.accept(self)
            finally:
                self.environment.pop_call_context()

    def visit_PropertyAccessExpression(self, node) -> Any:
        obj = self._require_loon_object(node.object_expr.accept(self), node.position)
        if not obj.is_valid_property(node.property_name):
            raise SemanticError(
                f"Cannot access property '{node.property_name}' on type "
                f"'{type_name(type_of(obj))}'.", node.position
            )
        return obj.get_property(node.property_name)

    def _require_loon_object(self, obj: Any, pos: Position) -> LoonObject:
        if not isinstance(obj, LoonObject):
            raise SemanticError(f"Type '{type_name(type_of(obj))}' has no properties or methods.", pos)
        return obj

    def visit_MethodCallExpression(self, node) -> Any:
        obj = self._require_loon_object(node.object_expr.accept(self), node.position)
        if not obj.is_valid_method(node.method_name):
            raise SemanticError(
                f"Type '{type_name(type_of(obj))}' has no method '{node.method_name}'.", node.position
            )
        if node.method_name in type(obj)._DOLLAR_METHODS:
            args = self._resolve_dollar_args(node, obj)
        else:
            args = [arg.accept(self) for arg in node.arguments]
        with self._runtime_errors(node.position):
            return getattr(obj, node.method_name)(*args)

    def _resolve_dollar_args(self, node, obj) -> list:
        if len(node.arguments) != 1:
            raise SemanticError(
                f"Method '{node.method_name}' expects exactly 1 argument, "
                f"got {len(node.arguments)}.", node.position
            )
        [dollar_expr] = node.arguments
        if node.method_name in type(obj)._ORDER_DOLLAR_METHODS:
            return [partial(self._eval_order_key, dollar_expr, node.position)]
        if node.method_name in type(obj)._BOOL_DOLLAR_METHODS:
            return [partial(self._eval_bool_predicate, dollar_expr, node.position)]
        return [partial(self._eval_with_dollar, dollar_expr)]

    def _eval_bool_predicate(self, expr_node, pos: Position, element) -> bool:
        result = self._eval_with_dollar(expr_node, element)
        return implicit_bool(result, pos)

    def _eval_with_dollar(self, expr_node, element) -> Any:
        context = self.environment.get_call_context()
        context.add_local_variable('$', element)
        try:
            return expr_node.accept(self)
        finally:
            context.remove_variable('$')

    def _eval_order_key(self, expr_node, pos: Position, element) -> Any:
        result = self._eval_with_dollar(expr_node, element)
        result_type = type_of(result)
        if result_type not in (BuiltInType.INT, BuiltInType.FLOAT, BuiltInType.STRING):
            raise SemanticError(
                f"Order key must evaluate to 'int', 'float', or 'string', "
                f"got '{type_name(result_type)}'.",
                pos,
            )
        return result
