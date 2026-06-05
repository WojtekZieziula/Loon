import os
from parser.syntax_tree import Program, BuiltInTypeNode
from interpreter.type_system import type_name


def _format_type_node(type_node) -> str:
    if isinstance(type_node, BuiltInTypeNode):
        return type_name(type_node.type)
    return type_node.name


def print_function_listing(filename: str, program: Program) -> None:
    print(f"Functions defined in {os.path.basename(filename)}:")
    for func in program.functions.values():
        params = ", ".join(
            f"{_format_type_node(p.type_node)} {p.name}"
            for p in func.parameters
        )
        ret = f" {_format_type_node(func.return_type)}" if func.return_type else ""
        print(f"- {func.name}({params}){ret}")
