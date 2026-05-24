from typing import Any, List
from pathlib import Path

from interpreter.loon_types import LoonFile, LoonDirectory, LoonFileset
from interpreter.exceptions import SemanticError
from interpreter.environment import BuiltInFunction, Environment
from config import InterpreterConfig

# -- BUILTINS ---

def builtin_print(args: List[Any]) -> None:
    """print(arg1, arg2, ...)"""
    output = "".join(_to_string_representation(arg) for arg in args)
    print(output)

def builtin_input(args: List[Any]) -> str:
    """input(arg1, arg2, ...) string"""
    prompt = "".join(_to_string_representation(arg) for arg in args)
    return input(prompt)

def builtin_file(args: List[Any]) -> LoonFile:
    """File(string path)"""
    path_str, = _verify_args('File', args, [str])
    return LoonFile(path_str)

def builtin_directory(args: List[Any]) -> LoonDirectory:
    """Directory(string path)"""
    path_str, = _verify_args('Directory', args, [str])
    return LoonDirectory(path_str)

def builtin_fileset(args: List[Any]) -> LoonFileset:
    """Fileset(string path, int max_depth = 0)"""
    path_str, max_depth = _verify_args('Fileset', args, expected_types=[str, int], defaults=[0])
        
    if max_depth < -1:
        raise ValueError(f"max_depth cannot be less than -1 (got {max_depth}).")

    fileset = LoonFileset()
    target_path = Path(path_str).resolve()
    
    if target_path.is_dir():
        _populate_fileset(fileset, target_path, 0, max_depth)
    
    return fileset

def register_standard_library(env: Environment) -> None:
    """Loads all builtin functions to the environment."""
    env.try_add("print", BuiltInFunction("print", builtin_print))
    env.try_add("input", BuiltInFunction("input", builtin_input))
    env.try_add("File", BuiltInFunction("File", builtin_file))
    env.try_add("Directory", BuiltInFunction("Directory", builtin_directory))
    env.try_add("Fileset", BuiltInFunction("Fileset", builtin_fileset))

# --- HELPERS ---

_TYPE_NAMES = {
    str: "string",
    int: "int",
    float: "float",
    bool: "bool"
}

def _to_string_representation(val: Any) -> str:
    """Helper function, converts objects to their Loon string representation."""
    if type(val) is bool:
        return "true" if val else "false"
    return str(val)

def _verify_args(func_name: str, args: List[Any], expected_types: List[type], defaults: List[Any] = None) -> List[Any]:
    """
    Checks argument types and automatically pads missing optional arguments 
    with their default values, returning the complete list of arguments.
    """
    defaults = defaults or []
    max_args = len(expected_types)
    min_args = max_args - len(defaults)
    arg_count = len(args)

    if not (min_args <= arg_count <= max_args):
        expected_msg = f"exactly {max_args}" if min_args == max_args else f"between {min_args} and {max_args}"
        raise SemanticError(f"Function '{func_name}' expects {expected_msg} arguments, got {arg_count}.")
            
    padded_args = list(args)
    if arg_count < max_args:
        provided_defaults_count = arg_count - min_args
        padded_args.extend(defaults[provided_defaults_count:])
        
    for arg, expected in zip(padded_args, expected_types):
        arg_type = type(arg)
        if arg_type is not expected:
            exp_name = _TYPE_NAMES.get(expected, expected.__name__)
            act_name = _TYPE_NAMES.get(arg_type, arg_type.__name__)
            raise SemanticError(f"Type mismatch in '{func_name}': expected '{exp_name}', got '{act_name}'.")
            
    return padded_args

def _populate_fileset(fileset: LoonFileset, current_dir: Path, current_depth: int, max_depth: int) -> None:
    """Recursive helper to physically scan the disk and populate the fileset."""
    if current_depth > InterpreterConfig.max_recursion_depth:
        raise RecursionError(f"Maximum directory scanning depth ({InterpreterConfig.max_recursion_depth}) exceeded.")

    if max_depth != -1 and current_depth > max_depth:
        return
        
    for item in current_dir.iterdir():
        if item.is_file():
            fileset.add_element(LoonFile(str(item)))
        elif item.is_dir():
            fileset.add_element(LoonDirectory(str(item)))
            _populate_fileset(fileset, item, current_depth + 1, max_depth)
