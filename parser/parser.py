from lexer import Lexer

class ErrorHandler:
    pass

class Parser:
    def __init__(self, lexer: Lexer, errorHandler: ErrorHandler):
        self._lexer = lexer
        self._error_handler = errorHandler

    