import math
from typing import Any
from parser.syntax_tree import BuiltInType, Position
from interpreter.exceptions import SemanticError
from interpreter.type_system import type_of, type_name
from config import InterpreterConfig

_ADDITION_TABLE: dict[tuple, callable] = {
    (BuiltInType.STRING,    BuiltInType.STRING):     lambda l, r: l + r,
    (BuiltInType.INT,       BuiltInType.INT):        lambda l, r: l + r,
    (BuiltInType.FLOAT,     BuiltInType.FLOAT):      lambda l, r: l + r,
    (BuiltInType.INT,       BuiltInType.FLOAT):      lambda l, r: float(l) + r,
    (BuiltInType.FLOAT,     BuiltInType.INT):        lambda l, r: l + float(r),
    (BuiltInType.FILESET,   BuiltInType.FILESET):    lambda l, r: l + r,
    (BuiltInType.FILESET,   BuiltInType.FILE):       lambda l, r: l + r,
    (BuiltInType.FILESET,   BuiltInType.DIRECTORY):  lambda l, r: l + r,
    (BuiltInType.FILE,      BuiltInType.FILESET):    lambda l, r: r + l,
    (BuiltInType.DIRECTORY, BuiltInType.FILESET):    lambda l, r: r + l,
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

_ARITHMETIC_NEGATION_OPS: dict[type, callable] = {
    int:   lambda v: -v,
    float: lambda v: -v,
}

_EQUALITY_PAIRS: frozenset = frozenset({
    (BuiltInType.INT,       BuiltInType.INT),
    (BuiltInType.FLOAT,     BuiltInType.FLOAT),
    (BuiltInType.INT,       BuiltInType.FLOAT),
    (BuiltInType.FLOAT,     BuiltInType.INT),
    (BuiltInType.STRING,    BuiltInType.STRING),
    (BuiltInType.FILE,      BuiltInType.FILE),
    (BuiltInType.DIRECTORY, BuiltInType.DIRECTORY),
    (BuiltInType.FILESET,   BuiltInType.FILESET),
})


def _check_numeric_overflow(result: Any) -> None:
    if isinstance(result, int) and not (InterpreterConfig.int_min <= result <= InterpreterConfig.int_max):
        raise OverflowError("Integer overflow: result is out of the valid int range.")
    elif isinstance(result, float) and math.isinf(result):
        raise OverflowError("Float overflow: result exceeds the valid float range.")


def add(left: Any, right: Any, pos: Position) -> Any:
    left_type, right_type = type_of(left), type_of(right)
    op = _ADDITION_TABLE.get((left_type, right_type))
    if op is None:
        raise SemanticError(
            f"Cannot apply '+' to types '{type_name(left_type)}' and '{type_name(right_type)}'.", pos
        )
    result = op(left, right)
    _check_numeric_overflow(result)
    return result


def subtract(left: Any, right: Any, pos: Position) -> Any:
    left_type, right_type = type_of(left), type_of(right)
    op = _SUBTRACTION_TABLE.get((left_type, right_type))
    if op is None:
        raise SemanticError(
            f"Cannot apply '-' to types '{type_name(left_type)}' and '{type_name(right_type)}'.", pos
        )
    result = op(left, right)
    _check_numeric_overflow(result)
    return result


def multiply(left: Any, right: Any, pos: Position) -> Any:
    left_type, right_type = type_of(left), type_of(right)
    promote = _NUMERIC_PROMOTION_TABLE.get((left_type, right_type))
    if promote is None:
        raise SemanticError(
            f"Cannot apply '*' to types '{type_name(left_type)}' and '{type_name(right_type)}'.", pos
        )
    left, right = promote(left, right)
    result = left * right
    _check_numeric_overflow(result)
    return result


def divide(left: Any, right: Any, pos: Position) -> Any:
    left_type, right_type = type_of(left), type_of(right)
    op = _DIVISION_TABLE.get((left_type, right_type))
    if op is None:
        raise SemanticError(
            f"Cannot apply '/' to types '{type_name(left_type)}' and '{type_name(right_type)}'.", pos
        )
    if right == 0:
        raise ZeroDivisionError("Division by zero.")
    result = op(left, right)
    _check_numeric_overflow(result)
    return result


def negate(val: Any, pos: Position) -> Any:
    val_type = type_of(val)
    op = _ARITHMETIC_NEGATION_OPS.get(type(val))
    if op is None:
        raise SemanticError(
            f"Cannot apply unary '-' to type '{type_name(val_type)}'.", pos
        )
    result = op(val)
    _check_numeric_overflow(result)
    return result


def evaluate_equality(left: Any, right: Any, pos: Position) -> bool:
    left_type, right_type = type_of(left), type_of(right)
    if (left_type, right_type) in _EQUALITY_PAIRS or left_type == right_type:
        return left == right
    raise SemanticError(
        f"Cannot apply '==' to types '{type_name(left_type)}' and '{type_name(right_type)}'.", pos
    )


def less_than(left: Any, right: Any, pos: Position) -> bool:
    return _compare(left, right, '<', lambda l, r: l < r, pos)


def less_than_or_equal(left: Any, right: Any, pos: Position) -> bool:
    return _compare(left, right, '<=', lambda l, r: l <= r, pos)


def greater_than(left: Any, right: Any, pos: Position) -> bool:
    return _compare(left, right, '>', lambda l, r: l > r, pos)


def greater_than_or_equal(left: Any, right: Any, pos: Position) -> bool:
    return _compare(left, right, '>=', lambda l, r: l >= r, pos)


def _compare(left: Any, right: Any, op_str: str, op, pos: Position) -> bool:
    left_type, right_type = type_of(left), type_of(right)
    promote = _NUMERIC_PROMOTION_TABLE.get((left_type, right_type))
    if promote is None:
        raise SemanticError(
            f"Cannot apply '{op_str}' to types '{type_name(left_type)}' and '{type_name(right_type)}'.", pos
        )
    left, right = promote(left, right)
    return op(left, right)
