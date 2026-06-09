from typing import Any
from parser.syntax_tree import BuiltInType, Position
from interpreter.loon_types import LoonEnum, LoonEnumItem, LoonFile, LoonDirectory, LoonFileset, LoonError
from interpreter.exceptions import SemanticError

_PYTHON_TO_BUILTIN: dict[type, BuiltInType] = {
    int:           BuiltInType.INT,
    float:         BuiltInType.FLOAT,
    bool:          BuiltInType.BOOL,
    str:           BuiltInType.STRING,
    LoonFile:      BuiltInType.FILE,
    LoonDirectory: BuiltInType.DIRECTORY,
    LoonFileset:   BuiltInType.FILESET,
    LoonError:     BuiltInType.ERROR,
}

_TYPE_NAMES: dict = {
    BuiltInType.INT:       'int',
    BuiltInType.FLOAT:     'float',
    BuiltInType.BOOL:      'bool',
    BuiltInType.STRING:    'string',
    BuiltInType.FILE:      'File',
    BuiltInType.DIRECTORY: 'Directory',
    BuiltInType.FILESET:   'Fileset',
    BuiltInType.ERROR:     'Error',
}

_CAST_TABLE: dict[tuple, callable] = {
    (int,           BuiltInType.INT):        lambda v: v,
    (float,         BuiltInType.FLOAT):      lambda v: v,
    (bool,          BuiltInType.BOOL):       lambda v: v,
    (str,           BuiltInType.STRING):     lambda v: v,
    (LoonFile,      BuiltInType.FILE):       lambda v: v,
    (LoonDirectory, BuiltInType.DIRECTORY):  lambda v: v,
    (LoonFileset,   BuiltInType.FILESET):    lambda v: v,
    (LoonFile,      BuiltInType.STRING):     str,
    (LoonDirectory, BuiltInType.STRING):     str,
    (LoonFileset,   BuiltInType.STRING):     str,
    (LoonError,     BuiltInType.STRING):     str,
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


def type_of(value: Any) -> Any:
    if isinstance(value, LoonEnum) or isinstance(value, LoonEnumItem):
        return value.type_name
    return _PYTHON_TO_BUILTIN.get(type(value))


def type_name(type: Any) -> str:
    return _TYPE_NAMES.get(type, str(type))


def matches_type(value: Any, expected_type: Any) -> bool:
    return type_of(value) == expected_type


def require_type(expected_type: Any, value: Any, pos: Position, message: str = None) -> None:
    if not matches_type(value, expected_type):
        raise SemanticError(
            message or (
                f"Type mismatch: expected '{type_name(expected_type)}', "
                f"got '{type_name(type_of(value))}'."
            ),
            pos,
        )


def implicit_bool(value: Any, pos: Position) -> bool:
    converter = _CAST_TABLE.get((type(value), BuiltInType.BOOL))
    if converter is None:
        raise SemanticError(
            f"Type '{type_name(type_of(value))}' cannot be implicitly converted to 'bool'.",
            pos,
        )
    return converter(value)


def cast(value: Any, target_type: Any, pos: Position) -> Any:
    converter = _CAST_TABLE.get((type(value), target_type))
    if converter is None:
        if type_of(value) == target_type:
            return value
        raise SemanticError(
            f"Cannot cast '{type_name(type_of(value))}' to '{type_name(target_type)}'.", pos
        )
    return converter(value)
