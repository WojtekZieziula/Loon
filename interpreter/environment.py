from typing import Any, Dict, Optional
from interpreter.exceptions import SemanticError

class Environment:
    def __init__(self):
        self.symbols: Dict[str, Any] = {}

    def try_add(self, name: str, obj: Any) -> bool:
        if name in self.symbols:
            return False
        self.symbols[name] = obj
        return True
    
    def get(self, name: str) -> Optional[Any]:
        return self.symbols.get(name)
