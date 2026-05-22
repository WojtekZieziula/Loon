from typing import Any, Dict, Optional, List
from interpreter.exceptions import SemanticError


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
