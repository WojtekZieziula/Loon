from typing import Any, Dict, Optional, List, Callable, TYPE_CHECKING
from interpreter.exceptions import SemanticError

if TYPE_CHECKING:
    from interpreter.interpreter import InterpreterVisitor

class BuiltInFunction:
    def __init__(self, name: str, native_callable: Callable[[List[Any]], Any]):
        self.name = name
        self.native_callable = native_callable

    def accept(self, visitor: 'InterpreterVisitor') -> Any:
        context = visitor.environment.get_call_context()
        return self.native_callable(context.arguments)

class CallContext:
    def __init__(self, arguments: List[Any]):
        self.arguments = arguments
        self.variables: Dict[str, Any] = {}

    def add_local_variable(self, name: str, value: Any):
        self.variables[name] = value

class Environment:
    def __init__(self):
        self.symbols: Dict[str, Any] = {}
        self.call_stack: List[CallContext] = []

    def try_add(self, name: str, obj: Any) -> bool:
        if name in self.symbols:
            return False
        self.symbols[name] = obj
        return True
    
    def get(self, name: str) -> Optional[Any]:
        return self.symbols.get(name)
    
    def push_call_context(self, args: List[Any]):
        self.call_stack.append(CallContext(args))

    def get_call_context(self) -> CallContext:
        return self.call_stack[-1]
    
    def pop_call_context(self) -> None:
        self.call_stack.pop()
