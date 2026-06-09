import argparse
import sys
from lexer.stream_reader import StreamReader
from lexer.lexer import Lexer
from parser.parser import Parser, ParseError
from parser.tree_printer import TreePrinterVisitor
from interpreter.interpreter import InterpreterVisitor
from interpreter.exceptions import SemanticError, LoonError
from interpreter.program_listing import print_function_listing
from config import InterpreterConfig

sys.setrecursionlimit(50 * InterpreterConfig.max_recursion_depth)


def main():
    parser = argparse.ArgumentParser(description="Loon Language Interpreter")
    parser.add_argument("file", help="The .loon source file to interpret")
    parser.add_argument("function", nargs="?", default=None, help="The entry function name")
    parser.add_argument("args", nargs=argparse.REMAINDER, help="Arguments passed to the entry function")

    args = parser.parse_args()

    try:
        with open(args.file, "r", encoding="utf-8") as stream:
            reader = StreamReader(stream)
            lexer = Lexer(reader)
            parser = Parser(lexer)
            program = parser.parse_program()

            if args.function is None:
                print_function_listing(args.file, program)
            else:
                # tree_printer = TreePrinterVisitor()
                # program.accept(tree_printer)
                interpreter = InterpreterVisitor(entry_function_name=args.function, entry_args=args.args)
                program.accept(interpreter)

    except ValueError as e:
        print(f"{e}", file=sys.stderr)
    except ParseError as e:
        print(f"{e}", file=sys.stderr)
    except SemanticError as e:
        print(f"{e}", file=sys.stderr)
    except LoonError as e:
        print(f"[Runtime Error] {e.source}: {e}", file=sys.stderr)
    except FileNotFoundError:
        print(f"Critical Error: File '{args.file}' not found.", file=sys.stderr)


if __name__ == "__main__":
    main()
