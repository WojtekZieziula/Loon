from typing import Any, Dict, List, Optional
from config import InterpreterConfig


class CallContext:
    def __init__(self, arguments: List[Any], call_position: Optional[Any] = None):
        self._arguments: List[Any] = arguments
        self._variables: Dict[str, Any] = {}
        self.call_position = call_position
        self.return_type: Optional[Any] = None
        self.return_value: Optional[Any] = None
        self.should_return: bool = False
        self.should_break: bool = False
        self.should_continue: bool = False
        self.loop_depth: int = 0

    @property
    def arguments(self) -> List[Any]:
        return self._arguments

    def add_local_variable(self, name: str, value: Any) -> None:
        self._variables[name] = value

    def get_variable(self, name: str) -> Optional[Any]:
        return self._variables.get(name)

    def has_variable(self, name: str) -> bool:
        return name in self._variables

    def remove_variable(self, name: str) -> None:
        self._variables.pop(name, None)

    def get_variable_names(self) -> set[str]:
        return set(self._variables.keys())

class Environment:
    def __init__(self):
        self._symbols: Dict[str, Any] = {}
        self._call_stack: List[CallContext] = []
        self.call_depth: int = 0

    def try_add(self, name: str, obj: Any) -> bool:
        if name in self._symbols:
            return False
        self._symbols[name] = obj
        return True

    def get(self, name: str) -> Optional[Any]:
        return self._symbols.get(name)

    def push_call_context(self, args: List[Any], call_position: Optional[Any] = None) -> None:
        if self.call_depth >= InterpreterConfig.max_recursion_depth:
            raise RecursionError(
                f"Maximum recursion depth ({InterpreterConfig.max_recursion_depth}) exceeded."
            )
        self.call_depth += 1
        self._call_stack.append(CallContext(args, call_position))

    def get_call_context(self) -> CallContext:
        return self._call_stack[-1]

    def pop_call_context(self) -> None:
        self.call_depth -= 1
        self._call_stack.pop()
