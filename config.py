from dataclasses import dataclass

@dataclass
class LexerConfig:
    max_identifier_length: int = 255
    max_int_value: int = 9223372036854775808
    max_significant_digits: int = 15
    max_string_length: int = 4096
    max_comment_length: int = 4096

@dataclass
class InterpreterConfig:
    max_recursion_depth: int = 1000
    max_scan_depth: int = 1000
    int_min: int = -9_223_372_036_854_775_808
    int_max: int =  9_223_372_036_854_775_807
