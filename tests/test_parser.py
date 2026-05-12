import unittest
from lexer.tokens import Token, TokenType
from parser.error_handler import ErrorHandler
from parser.parser import Parser
from parser.syntax_tree import *

class MockLexer:
    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.current_idx = 0

    def get_next_token(self) -> Token:
        if self.current_idx < len(self.tokens):
            token = self.tokens[self.current_idx]
            self.current_idx += 1
            return token
        return Token(TokenType.EOF, "", 1, 1, 0)
    
class TestParserUnit(unittest.TestCase):
    
    def _create_parser(self, tokens: list[Token]) -> tuple[Parser, ErrorHandler]:
        lexer = MockLexer(tokens)
        error_handler = ErrorHandler()
        parser = Parser(lexer, error_handler)
        return parser, error_handler

    def _create_token(self, token_type: TokenType, value: any = "") -> Token:
        """Helper to create dummy tokens with default positions to keep tests clean."""
        return Token(type=token_type, value=value, line=1, column=1, offset=0)
    
    def _assert_literal_parsing(self, token_type: TokenType, token_value, expected_class, expected_ast_value):
        """Helper for testing standard literal parsing."""
        tokens = [
            self._create_token(token_type, token_value),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        
        result = parser._try_parse_literal()
        
        self.assertIsInstance(result, expected_class)
        self.assertEqual(result.value, expected_ast_value)
        self.assertEqual(parser._current_token.type, TokenType.EOF)

    def test_try_parse_literal_all_types(self):
        """Test parsing all valid literal types using a helper."""
        self._assert_literal_parsing(TokenType.INT_LITERAL, 42, IntLiteralExpression, 42)
        self._assert_literal_parsing(TokenType.FLOAT_LITERAL, 3.1415, FloatLiteralExpression, 3.1415)
        self._assert_literal_parsing(TokenType.STRING_LITERAL, "hello", StringLiteralExpression, "hello")
        self._assert_literal_parsing(TokenType.TRUE, True, BoolLiteralExpression, True)
        self._assert_literal_parsing(TokenType.FALSE, False, BoolLiteralExpression, False)

    def test_try_parse_literal_returns_none_for_non_literal(self):
        """Test that the function returns None and does NOT consume the token if it's not a literal."""
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "my_variable"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        
        result = parser._try_parse_literal()

        self.assertIsNone(result)
        self.assertEqual(parser._current_token.type, TokenType.IDENTIFIER)
        self.assertEqual(parser._current_token.value, "my_variable")

    if __name__ == '__main__':
        unittest.main()