from typing import Any, TYPE_CHECKING
from parser.syntax_tree import Parameter, Position, BuiltInTypeNode, BuiltInType, IntLiteralExpression
from interpreter.loon_types import LoonFile, LoonDirectory, LoonFileset, LoonEnum

if TYPE_CHECKING:
    from interpreter.interpreter import InterpreterVisitor

_DUMMY_POS = Position(0, 0)


class BuiltInFunctionNode:
    def __init__(self, name: str, parameters: list[Parameter], native_callable):
        self.name = name
        self.parameters = parameters
        self.native_callable = native_callable

    def accept(self, visitor: 'InterpreterVisitor') -> Any:
        return visitor.visit_BuiltInFunctionNode(self)


def _make_param(name: str, builtin_type: BuiltInType, default_value=None) -> Parameter:
    return Parameter(_DUMMY_POS, BuiltInTypeNode(_DUMMY_POS, builtin_type), name, default_value)


def _to_string(val: Any) -> str:
    if type(val) is bool:
        return "true" if val else "false"
    return str(val)


def _builtin_print(*args: Any) -> None:
    print("".join(_to_string(arg) for arg in args))


def _builtin_input(*args: Any) -> str:
    return input("".join(_to_string(arg) for arg in args))


def _builtin_file(path: str) -> LoonFile:
    return LoonFile(path)


def _builtin_directory(path: str) -> LoonDirectory:
    return LoonDirectory(path)


def _builtin_fileset(path: str, max_depth: int) -> LoonFileset:
    return LoonFileset(path, max_depth)


_BUILTIN_TYPE_NAMES = [
    ("int",    BuiltInType.INT),
    ("float",  BuiltInType.FLOAT),
    ("bool",   BuiltInType.BOOL),
    ("string", BuiltInType.STRING),
]

_BUILTIN_NODES = [
    BuiltInFunctionNode("print",     [], _builtin_print),
    BuiltInFunctionNode("input",     [], _builtin_input),
    BuiltInFunctionNode("File",      [_make_param("path", BuiltInType.STRING)], _builtin_file),
    BuiltInFunctionNode("Directory", [_make_param("path", BuiltInType.STRING)], _builtin_directory),
    BuiltInFunctionNode("Fileset",   [
        _make_param("path", BuiltInType.STRING),
        _make_param("max_depth", BuiltInType.INT, IntLiteralExpression(_DUMMY_POS, 0)),
    ], _builtin_fileset),
]

_ERROR_CODES = [
    ("ValueError",       1),
    ("PermissionError",  2),
    ("IOError",          3),
    ("LimitExceeded",    4),
    ("ArithmeticError",  5),
    ("UnknownError",    99),
]

def register_standard_library(env) -> None:
    for name, builtin_type in _BUILTIN_TYPE_NAMES:
        env.try_add(name, builtin_type)

    for node in _BUILTIN_NODES:
        env.try_add(node.name, node)

    error_enum = LoonEnum("Error")
    for name, val in _ERROR_CODES:
        error_enum.add_item(name, val)
        env.try_add(name, error_enum.items[name])
    env.try_add("Error", error_enum)


PROTECTED_BUILTIN_NAMES: frozenset = frozenset(
    [node.name for node in _BUILTIN_NODES] +
    [name for name, _ in _BUILTIN_TYPE_NAMES] +
    [name for name, _ in _ERROR_CODES] +
    ["Error", "$"]
)
