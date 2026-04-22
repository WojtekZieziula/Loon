from dataclasses import dataclass

@dataclass
class InterpreterConfig:
    max_identifier_length: int = 255
