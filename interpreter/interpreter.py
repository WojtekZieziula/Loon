from typing import Any, Tuple, List
from enum import Enum, auto

from parser.visitor import Visitor
from parser.syntax_tree import BuiltInType, Position, FunctionDeclaration, IdentifierExpression

from interpreter.environment import Environment, CallContext
from interpreter.loon_types import LoonObject, LoonEnum, LoonEnumItem, LoonFile, LoonDirectory, LoonFileset
from interpreter.exceptions import SemanticError, LoonRuntimeError
from interpreter.builtins import BuiltInFunctionNode, register_standard_library


_CLI_CONVERTERS: dict[BuiltInType, callable] = {
    BuiltInType.STRING: str,
    BuiltInType.INT:    int,
    BuiltInType.FLOAT:  float,
    BuiltInType.BOOL:   lambda v: v == "true",
}

_TYPE_NAMES: dict = {t: t.name.lower() for t in BuiltInType}

_CAST_TABLE: dict[tuple, callable] = {
    (int,           BuiltInType.INT):        lambda v: v,
    (float,         BuiltInType.FLOAT):      lambda v: v,
    (bool,          BuiltInType.BOOL):       lambda v: v,
    (str,           BuiltInType.STRING):     lambda v: v,
    (LoonFile,      BuiltInType.FILE):       lambda v: v,
    (LoonDirectory, BuiltInType.DIRECTORY):  lambda v: v,
    (LoonFileset,   BuiltInType.FILESET):    lambda v: v,
    (int,           BuiltInType.STRING):     str,
    (float,         BuiltInType.STRING):     str,
    (bool,          BuiltInType.STRING):     lambda v: "true" if v else "false",
    (LoonEnumItem,  BuiltInType.STRING):     lambda v: v.item_name,
    (float,         BuiltInType.INT):        int,
    (str,           BuiltInType.INT):        int,
    (LoonEnumItem,  BuiltInType.INT):        lambda v: v.value,
    (int,           BuiltInType.FLOAT):      float,
    (str,           BuiltInType.FLOAT):      float,
    (int,           BuiltInType.BOOL):       bool,
    (float,         BuiltInType.BOOL):       bool,
    (str,           BuiltInType.BOOL):       lambda v: v != "",
    (LoonFile,      BuiltInType.BOOL):       lambda v: v.path_obj.is_file(),
    (LoonDirectory, BuiltInType.BOOL):       lambda v: v.path_obj.is_dir(),
    (LoonFileset,   BuiltInType.BOOL):       lambda v: v.count > 0,
}

class _LoopSignal(Enum):
    PROCEED  = auto()
    BREAK    = auto()
    CONTINUE = auto()

_PYTHON_TO_BUILTIN: dict[type, BuiltInType] = {
    int:          BuiltInType.INT,
    float:        BuiltInType.FLOAT,
    bool:         BuiltInType.BOOL,
    str:          BuiltInType.STRING,
    LoonFile:     BuiltInType.FILE,
    LoonDirectory: BuiltInType.DIRECTORY,
    LoonFileset:  BuiltInType.FILESET,
}

# ======================================================================

_ARITHMETIC_NEGATION_OPS: dict[type, callable] = {
    int:   lambda v: -v,
    float: lambda v: -v,
}

_EQUALITY_TABLE: dict[tuple, callable] = {
    (int,           int):           lambda l, r: l == r,
    (float,         float):         lambda l, r: l == r,
    (int,           float):         lambda l, r: float(l) == r,
    (float,         int):           lambda l, r: l == float(r),
    (str,           str):           lambda l, r: l == r,
    (LoonFile,      LoonFile):      lambda l, r: l.path == r.path,
    (LoonDirectory, LoonDirectory): lambda l, r: l.path == r.path,
    (LoonFileset,   LoonFileset):   lambda l, r: l == r,
}

_ADDITION_TABLE: dict[tuple, callable] = {
    (BuiltInType.STRING,  BuiltInType.STRING):    lambda l, r: l + r,
    (BuiltInType.INT,     BuiltInType.INT):        lambda l, r: l + r,
    (BuiltInType.FLOAT,   BuiltInType.FLOAT):      lambda l, r: l + r,
    (BuiltInType.INT,     BuiltInType.FLOAT):      lambda l, r: float(l) + r,
    (BuiltInType.FLOAT,   BuiltInType.INT):        lambda l, r: l + float(r),
    (BuiltInType.FILESET, BuiltInType.FILESET):    lambda l, r: l + r,
    (BuiltInType.FILESET, BuiltInType.FILE):       lambda l, r: l + r,
    (BuiltInType.FILESET, BuiltInType.DIRECTORY):  lambda l, r: l + r,
}

_SUBTRACTION_TABLE: dict[tuple, callable] = {
    (BuiltInType.INT,     BuiltInType.INT):        lambda l, r: l - r,
    (BuiltInType.FLOAT,   BuiltInType.FLOAT):      lambda l, r: l - r,
    (BuiltInType.INT,     BuiltInType.FLOAT):      lambda l, r: float(l) - r,
    (BuiltInType.FLOAT,   BuiltInType.INT):        lambda l, r: l - float(r),
    (BuiltInType.FILESET, BuiltInType.FILESET):    lambda l, r: l - r,
    (BuiltInType.FILESET, BuiltInType.FILE):       lambda l, r: l - r,
    (BuiltInType.FILESET, BuiltInType.DIRECTORY):  lambda l, r: l - r,
}

_NUMERIC_PROMOTION_TABLE: dict[tuple, callable] = {
    (BuiltInType.INT,   BuiltInType.INT):   lambda l, r: (l, r),
    (BuiltInType.FLOAT, BuiltInType.FLOAT): lambda l, r: (l, r),
    (BuiltInType.INT,   BuiltInType.FLOAT): lambda l, r: (float(l), r),
    (BuiltInType.FLOAT, BuiltInType.INT):   lambda l, r: (l, float(r)),
}

_DIVISION_TABLE: dict[tuple, callable] = {
    (BuiltInType.INT,   BuiltInType.INT):   lambda l, r: int(l / r),
    (BuiltInType.FLOAT, BuiltInType.FLOAT): lambda l, r: l / r,
    (BuiltInType.INT,   BuiltInType.FLOAT): lambda l, r: float(l) / r,
    (BuiltInType.FLOAT, BuiltInType.INT):   lambda l, r: l / float(r),
}


# ===================================================================

class InterpreterVisitor(Visitor):
    def __init__(self, entry_function_name: str = "main", entry_args: list[str] = None):
        self.entry_function_name = entry_function_name
        self.entry_args = entry_args or []
        self.environment = Environment()
        self._caught_error = None
        
    def visit_BuiltInTypeNode(self, node) -> BuiltInType:
        return node.type

    def visit_CustomTypeNode(self, node) -> str:
        return node.name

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

        target_function_node = self.environment.get(self.entry_function_name)
        if not target_function_node:
            raise SemanticError(f"Function '{self.entry_function_name}' not found.")

        self.environment.push_call_context(self._convert_cli_args(target_function_node))
        result = target_function_node.accept(self)
        self.environment.pop_call_context()

        return result

    def _convert_cli_args(self, func_node: FunctionDeclaration) -> List[any]:
        converted = []
        for raw, param_node in zip(self.entry_args, func_node.parameters):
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
                    f"Cannot convert '{raw}' to '{param_type.name.lower()}' for parameter '{param_node.name}'."
                )
        return converted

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
                f"Function '{node.name}' must return a value of type '{fun_context.return_type}'.",
                node.position,
            )

        return fun_context.return_value
    
    def _bind_parameters(self, node: Any, context: CallContext) -> None:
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

    def _bind_param(self, param_node: Any, value: Any, context: CallContext) -> None:
        param_name, expected_type = param_node.accept(self)
        self._require_type(expected_type, value, context.call_position)
        context.add_local_variable(param_name, value)

    def _require_type(self, expected_type: Any, value: Any, pos: Position) -> None:
        if not self._matches_type(value, expected_type):
            raise SemanticError(
                f"Type mismatch: expected '{_TYPE_NAMES.get(expected_type, expected_type)}', "
                f"got '{type(value).__name__}'.",
                pos,
            )

    def _matches_type(self, value: Any, expected_type: Any) -> bool:
        return self._type_of(value) == expected_type

    def _type_of(self, value: Any) -> Any:
        if isinstance(value, LoonEnumItem):
            return value.type_name
        return _PYTHON_TO_BUILTIN.get(type(value))

    def visit_BuiltInFunctionNode(self, node: BuiltInFunctionNode) -> Any:
        fun_context = self.environment.get_call_context()
        if node.parameters:
            self._bind_parameters(node, fun_context)
            resolved_args = [fun_context.get_variable(param.name) for param in node.parameters]
        else:
            resolved_args = fun_context.arguments
        return node.native_callable(resolved_args)

    def visit_Parameter(self, node) -> Tuple[str, Any]:
        expected_type = node.type_node.accept(self)
        return node.name, expected_type

    def visit_Block(self, node) -> None:
        context = self.environment.get_call_context()
        vars_before = context.get_variable_names()
        for stmt in node.statements:
            stmt.accept(self)
            if context.should_return or context.should_break or context.should_continue:
                break
        self._cleanup_scope(context, vars_before)

    def _cleanup_scope(self, context: CallContext, vars_before: set) -> None:
        for var in (context.get_variable_names() - vars_before):
            context.remove_variable(var)

    def visit_IfStatement(self, node) -> None:
        if self._implicit_bool(node.condition.accept(self), node.position):
            node.body.accept(self)
            return

        for elif_block in node.elif_blocks:
            if elif_block.accept(self):
                return

        if node.else_body is not None:
            node.else_body.accept(self)        

    def visit_ElifBlock(self, node) -> bool:
        if self._implicit_bool(node.condition.accept(self), node.position):
            node.body.accept(self)
            return True
        return False
    
    def _implicit_bool(self, value: Any, pos: Position) -> bool:
        converter = _CAST_TABLE.get((type(value), BuiltInType.BOOL))
        if converter is None:
            raise SemanticError(
                f"Type '{type(value).__name__}' cannot be implicitly converted to 'bool'.",
                pos,
            )
        return converter(value)

    def visit_WhileStatement(self, node) -> None:
        context = self.environment.get_call_context()
        context.loop_depth += 1
        try:
            while self._implicit_bool(node.condition.accept(self), node.position):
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
        self._require_type(BuiltInType.FILESET, collection, node.position)

        context = self.environment.get_call_context()

        if context.has_variable(node.iterator_name):
            raise SemanticError(
                f"Iterator '{node.iterator_name}' shadows an existing variable.",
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

    def _check_loop_flags(self, context: CallContext) -> _LoopSignal:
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
            self._require_type(context.return_type, value, node.position)
            context.return_value = value
        elif context.return_type is not None:
            raise SemanticError(
                f"Missing return value: expected '{context.return_type}'.", node.position
            )

        context.should_return = True

    def visit_TryCatchStatement(self, node) -> None:
        try:
            node.try_block.accept(self)
        except LoonRuntimeError as e:
            self._caught_error = e.loon_error
            for catch_block in node.catch_blocks:
                if catch_block.accept(self):
                    return
            raise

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
        if not isinstance(node.left, IdentifierExpression):
            raise SemanticError("L-Value violation: left side must be a variable.", node.position)

        value = node.right.accept(self)
        context = self.environment.get_call_context()

        if context.has_variable(node.left.name):
            self._require_type(self._type_of(context.get_variable(node.left.name)), value, node.position)

        context.add_local_variable(node.left.name, value)
        return value

    def visit_AdditionExpression(self, node) -> Any:
        left, right = node.left.accept(self), node.right.accept(self)
        op = _ADDITION_TABLE.get((self._type_of(left), self._type_of(right)))
        if op is None:
            raise SemanticError(
                f"Cannot apply '+' to types '{type(left).__name__}' and '{type(right).__name__}'.", node.position
            )
        return op(left, right)

    def visit_SubtractionExpression(self, node) -> Any:
        left, right = node.left.accept(self), node.right.accept(self)
        op = _SUBTRACTION_TABLE.get((self._type_of(left), self._type_of(right)))
        if op is None:
            raise SemanticError(
                f"Cannot apply '-' to types '{type(left).__name__}' and '{type(right).__name__}'.", node.position
            )
        return op(left, right)

    def visit_MultiplicationExpression(self, node) -> Any:
        left, right = node.left.accept(self), node.right.accept(self)
        promote = _NUMERIC_PROMOTION_TABLE.get((self._type_of(left), self._type_of(right)))
        if promote is None:
            raise SemanticError(
                f"Cannot apply '*' to types '{type(left).__name__}' and '{type(right).__name__}'.", node.position
            )
        left, right = promote(left, right)
        return left * right

    def visit_DivisionExpression(self, node) -> Any:
        left, right = node.left.accept(self), node.right.accept(self)
        op = _DIVISION_TABLE.get((self._type_of(left), self._type_of(right)))
        if op is None:
            raise SemanticError(
                f"Cannot apply '/' to types '{type(left).__name__}' and '{type(right).__name__}'.", node.position
            )
        if right == 0:
            raise SemanticError("Division by zero.", node.position)
        return op(left, right)

    def visit_LessThanExpression(self, node) -> bool:
        left, right = node.left.accept(self), node.right.accept(self)
        promote = _NUMERIC_PROMOTION_TABLE.get((self._type_of(left), self._type_of(right)))
        if promote is None:
            raise SemanticError(f"Cannot apply '<' to types '{type(left).__name__}' and '{type(right).__name__}'.", node.position)
        left, right = promote(left, right)
        return left < right

    def visit_LessThanOrEqualExpression(self, node) -> bool:
        left, right = node.left.accept(self), node.right.accept(self)
        promote = _NUMERIC_PROMOTION_TABLE.get((self._type_of(left), self._type_of(right)))
        if promote is None:
            raise SemanticError(f"Cannot apply '<=' to types '{type(left).__name__}' and '{type(right).__name__}'.", node.position)
        left, right = promote(left, right)
        return left <= right

    def visit_GreaterThanExpression(self, node) -> bool:
        left, right = node.left.accept(self), node.right.accept(self)
        promote = _NUMERIC_PROMOTION_TABLE.get((self._type_of(left), self._type_of(right)))
        if promote is None:
            raise SemanticError(f"Cannot apply '>' to types '{type(left).__name__}' and '{type(right).__name__}'.", node.position)
        left, right = promote(left, right)
        return left > right

    def visit_GreaterThanOrEqualExpression(self, node) -> bool:
        left, right = node.left.accept(self), node.right.accept(self)
        promote = _NUMERIC_PROMOTION_TABLE.get((self._type_of(left), self._type_of(right)))
        if promote is None:
            raise SemanticError(f"Cannot apply '>=' to types '{type(left).__name__}' and '{type(right).__name__}'.", node.position)
        left, right = promote(left, right)
        return left >= right






    def _evaluate_equality(self, left: Any, right: Any, pos: Position) -> bool:
        # to wyglada dziwnie i trzeba zmienic
        if isinstance(left, LoonEnumItem) and isinstance(right, LoonEnumItem):
            if left.type_name != right.type_name:
                raise SemanticError(
                    f"Cannot compare enum items of different types: '{left.type_name}' and '{right.type_name}'.",
                    pos,
                )
            return left == right

        op = _EQUALITY_TABLE.get((type(left), type(right)))
        if op is None:
            raise SemanticError(
                f"Cannot apply '==' to types '{type(left).__name__}' and '{type(right).__name__}'.",
                pos,
            )
        return op(left, right)

    def _compound_assign(self, node, result: Any) -> Any:
        if not isinstance(node.left, IdentifierExpression):
            raise SemanticError("L-Value violation: left side must be a variable.", node.position)
        context = self.environment.get_call_context()
        self._require_type(self._type_of(context.get_variable(node.left.name)), result, node.position)
        context.add_local_variable(node.left.name, result)
        return result

    def visit_AddAssignmentExpression(self, node) -> Any:
        left, right = node.left.accept(self), node.right.accept(self)
        op = _ADDITION_TABLE.get((self._type_of(left), self._type_of(right)))
        if op is None:
            raise SemanticError(f"Cannot apply '+=' to types '{type(left).__name__}' and '{type(right).__name__}'.", node.position)
        return self._compound_assign(node, op(left, right))

    def visit_SubtractAssignmentExpression(self, node) -> Any:
        left, right = node.left.accept(self), node.right.accept(self)
        op = _SUBTRACTION_TABLE.get((self._type_of(left), self._type_of(right)))
        if op is None:
            raise SemanticError(f"Cannot apply '-=' to types '{type(left).__name__}' and '{type(right).__name__}'.", node.position)
        return self._compound_assign(node, op(left, right))

    def visit_MultiplyAssignmentExpression(self, node) -> Any:
        left, right = node.left.accept(self), node.right.accept(self)
        promote = _NUMERIC_PROMOTION_TABLE.get((self._type_of(left), self._type_of(right)))
        if promote is None:
            raise SemanticError(f"Cannot apply '*=' to types '{type(left).__name__}' and '{type(right).__name__}'.", node.position)
        left, right = promote(left, right)
        return self._compound_assign(node, left * right)

    def visit_DivideAssignmentExpression(self, node) -> Any:
        left, right = node.left.accept(self), node.right.accept(self)
        op = _DIVISION_TABLE.get((self._type_of(left), self._type_of(right)))
        if op is None:
            raise SemanticError(f"Cannot apply '/=' to types '{type(left).__name__}' and '{type(right).__name__}'.", node.position)
        if right == 0:
            raise SemanticError("Division by zero.", node.position)
        return self._compound_assign(node, op(left, right))

    def visit_OrExpression(self, node) -> bool:
        left = self._implicit_bool(node.left.accept(self), node.position)
        right = self._implicit_bool(node.right.accept(self), node.position)
        return left or right

    def visit_AndExpression(self, node) -> bool:
        left = self._implicit_bool(node.left.accept(self), node.position)
        right = self._implicit_bool(node.right.accept(self), node.position)
        return left and right

    def visit_EqualsExpression(self, node) -> bool:
        return self._evaluate_equality(node.left.accept(self), node.right.accept(self), node.position)

    def visit_NotEqualsExpression(self, node) -> bool:
        return not self._evaluate_equality(node.left.accept(self), node.right.accept(self), node.position)

    def visit_IsExpression(self, node) -> bool:
        val = node.left.accept(self)
        target = node.right.accept(self)
        return self._matches_type(val, target)

    def visit_ArithmeticNegationExpression(self, node) -> Any:
        val = node.operand.accept(self)
        op = _ARITHMETIC_NEGATION_OPS.get(type(val))
        if op is None:
            raise SemanticError(
                f"Cannot apply unary '-' to type '{type(val).__name__}'.",
                node.position,
            )
        return op(val)

    def visit_LogicalNotExpression(self, node) -> bool:
        val = node.operand.accept(self)
        return not self._implicit_bool(val, node.position)

    def visit_IntLiteralExpression(self, node) -> int:
        return node.value

    def visit_FloatLiteralExpression(self, node) -> float:
        return node.value

    def visit_BoolLiteralExpression(self, node) -> bool:
        return node.value

    def visit_StringLiteralExpression(self, node) -> str:
        return node.value

    def visit_CastExpression(self, node) -> Any:
        val = node.operand.accept(self)
        target_type = node.target_type.accept(self)

        converter = _CAST_TABLE.get((type(val), target_type))
        if converter is None:
            raise SemanticError(
                f"Cannot cast '{type(val).__name__}' to '{target_type}'.", node.position
            )

        try:
            return converter(val)
        except ValueError:
            # TODO: LoonRuntimeError
            raise SemanticError(
                f"Cannot parse '{val}' as '{target_type.name.lower()}'.", node.position
            )

    def visit_IdentifierExpression(self, node) -> Any:
        context = self.environment.get_call_context()
        if context.has_variable(node.name):
            return context.get_variable(node.name)

        global_val = self.environment.get(node.name)
        if global_val is not None:
            return global_val

        raise SemanticError(f"Reference to an undeclared variable: '{node.name}'.", node.position)

    def visit_FunctionCallExpression(self, node) -> Any:
        # prowadzacy mowil ze wizytacja function calla ma miec nastepujacy przebieg:
        # zobaczenie czy my w ogole mamy taka funkcje, jesli tak to jest cool i mozemy ja wywolywac (tutaj moj domysl: jesli nie, to rzucamy exception)
        # wykonujemy ewaluacje wszystkich argumentów i zbieramy je do jakiejs kolekcji
        # tworzymy nowy callcontext dla funkcji wywolywanej, tam umieszczamy wszelkie dane na temat wywolywanej funkcji (łącznie z jej pozycja wywołania!)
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

        if not obj.is_valid_property(node.property_name):
            raise SemanticError(
                f"Type '{type(obj).__name__}' has no property '{node.property_name}'.",
                node.position,
            )

        return obj.get_property(node.property_name)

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
