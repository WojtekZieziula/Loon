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

    # =========================================================================
    # HELPER METHODS
    # =========================================================================

    def _assert_syntax_error(self, tokens: list[Token], parse_method_name: str, expected_error_msg: str):
        """Helper to verify that a parsing method raises a fatal exception with a specific message."""
        parser, error_handler = self._create_parser(tokens)
        parse_func = getattr(parser, parse_method_name)
        
        with self.assertRaisesRegex(Exception, "Compilation aborted due to syntax errors."):
            parse_func()
            
        self.assertTrue(error_handler.has_errors())
        self.assertIn(expected_error_msg, error_handler.errors[0])

    def _assert_returns_none(self, tokens: list[Token], parse_method_name: str, expected_token_type: TokenType):
        """Helper to verify that a parsing method returns None and does not consume the token."""
        parser, _ = self._create_parser(tokens)
        parse_func = getattr(parser, parse_method_name)
        
        result = parse_func()
        
        self.assertIsNone(result)
        self.assertEqual(parser._current_token.type, expected_token_type)

    # =========================================================================
    # TESTS FOR: _try_parse_unary
    # =========================================================================

    def test_try_parse_unary_returns_none(self):
        """Test that unary correctly propagates None if the token is completely invalid."""
        tokens = [self._create_token(TokenType.PLUS, "+"), self._create_token(TokenType.EOF)]
        self._assert_returns_none(tokens, "_try_parse_unary", TokenType.PLUS)
        
    def test_try_parse_unary_no_operator(self):
        """Test parsing an expression without any unary operators."""
        tokens = [self._create_token(TokenType.TRUE, True), self._create_token(TokenType.EOF)]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_unary()
        
        self.assertIsInstance(result, BoolLiteralExpression)
        self.assertEqual(result.value, True)

    def test_try_parse_unary_single_minus(self):
        tokens = [
            self._create_token(TokenType.MINUS, "-"),
            self._create_token(TokenType.INT_LITERAL, 41),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_unary()
        
        self.assertIsInstance(result, ArithmeticNegationExpression)
        self.assertIsInstance(result.operand, IntLiteralExpression)
        self.assertEqual(result.operand.value, 41)

    def test_try_parse_unary_single_not(self):
        tokens = [
            self._create_token(TokenType.NOT, "!"),
            self._create_token(TokenType.TRUE, True),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_unary()
        
        self.assertIsInstance(result, LogicalNotExpression)
        self.assertIsInstance(result.operand, BoolLiteralExpression)
        self.assertTrue(result.operand.value)

    def test_try_parse_unary_multiple_operators(self):
        tokens = [
            self._create_token(TokenType.NOT, "!"),
            self._create_token(TokenType.NOT, "!"),
            self._create_token(TokenType.TRUE, True),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_unary()
        
        self.assertIsInstance(result, LogicalNotExpression)
        inner_not = result.operand
        self.assertIsInstance(inner_not, LogicalNotExpression)
        self.assertTrue(inner_not.operand.value)

    def test_try_parse_unary_mixed_operators(self):
        tokens = [
            self._create_token(TokenType.NOT, "!"),
            self._create_token(TokenType.MINUS, "-"),
            self._create_token(TokenType.INT_LITERAL, 997),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_unary()
        
        self.assertIsInstance(result, LogicalNotExpression)
        inner_minus = result.operand
        self.assertIsInstance(inner_minus, ArithmeticNegationExpression)
        self.assertEqual(inner_minus.operand.value, 997)

    def test_try_parse_unary_missing_expression(self):
        tokens = [self._create_token(TokenType.MINUS, "-"), self._create_token(TokenType.EOF)]
        self._assert_syntax_error(tokens, "_try_parse_unary", "Expected expression after '-'.")

    # =========================================================================
    # TESTS FOR: _try_parse_cast
    # =========================================================================

    def test_try_parse_cast_returns_none(self):
        tokens = [self._create_token(TokenType.SEMICOLON, ";"), self._create_token(TokenType.EOF)]
        self._assert_returns_none(tokens, "_try_parse_cast", TokenType.SEMICOLON)

    def test_try_parse_cast_no_cast(self):
        tokens = [self._create_token(TokenType.STRING_LITERAL, "32190"), self._create_token(TokenType.EOF)]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_cast()
        
        self.assertIsInstance(result, StringLiteralExpression)
        self.assertEqual(result.value, "32190")

    def test_try_parse_cast_single(self):
        tokens = [
            self._create_token(TokenType.INT_LITERAL, 918),
            self._create_token(TokenType.AS, "as"),
            self._create_token(TokenType.FLOAT, "float"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_cast()
        
        self.assertIsInstance(result, CastExpression)
        self.assertEqual(result.operand.value, 918)
        self.assertEqual(result.target_type, "float")

    def test_try_parse_cast_multiple(self):
        tokens = [
            self._create_token(TokenType.STRING_LITERAL, "500.2"),
            self._create_token(TokenType.AS, "as"),
            self._create_token(TokenType.FLOAT, "float"),
            self._create_token(TokenType.AS, "as"),
            self._create_token(TokenType.INT, "int"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_cast()
        
        self.assertIsInstance(result, CastExpression)
        self.assertEqual(result.target_type, "int")
        self.assertIsInstance(result.operand, CastExpression)
        self.assertEqual(result.operand.target_type, "float")
        self.assertIsInstance(result.operand.operand, StringLiteralExpression)
        self.assertEqual(result.operand.operand.value, "500.2")

    def test_try_parse_cast_missing_type(self):
        tokens = [
            self._create_token(TokenType.INT_LITERAL, 11),
            self._create_token(TokenType.AS, "as"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_cast", "Expected type after 'as'.")

    # =========================================================================
    # TESTS FOR: _try_parse_postfix
    # =========================================================================

    def test_try_parse_postfix_returns_none_if_no_base_expr(self):
        tokens = [self._create_token(TokenType.PLUS, "+"), self._create_token(TokenType.EOF)]
        self._assert_returns_none(tokens, "_try_parse_postfix", TokenType.PLUS)
        
    def test_try_parse_postfix_base_expr_only(self):
        tokens = [self._create_token(TokenType.IDENTIFIER, "my_var"), self._create_token(TokenType.EOF)]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_postfix()
        self.assertIsInstance(result, IdentifierExpression)
        self.assertEqual(result.name, "my_var")

    def test_try_parse_postfix_single_property_access(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "object"),
            self._create_token(TokenType.DOT, "."),
            self._create_token(TokenType.IDENTIFIER, "property"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_postfix()
        
        self.assertIsInstance(result, PropertyAccessExpression)
        self.assertEqual(result.property_name, "property")
        self.assertEqual(result.object_expr.name, "object")

    def test_try_parse_postfix_multiple_property_access(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "a"),
            self._create_token(TokenType.DOT, "."),
            self._create_token(TokenType.IDENTIFIER, "b"),
            self._create_token(TokenType.DOT, "."),
            self._create_token(TokenType.IDENTIFIER, "c"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_postfix()
        
        self.assertEqual(result.property_name, "c")
        self.assertEqual(result.object_expr.property_name, "b")
        self.assertEqual(result.object_expr.object_expr.name, "a")

    def test_try_parse_postfix_method_call_empty_args(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "object"),
            self._create_token(TokenType.DOT, "."),
            self._create_token(TokenType.IDENTIFIER, "method"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_postfix()
        
        self.assertIsInstance(result, MethodCallExpression)
        self.assertEqual(result.method_name, "method")
        self.assertEqual(len(result.arguments), 0)

    def test_try_parse_postfix_method_call_with_args(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "object"),
            self._create_token(TokenType.DOT, "."),
            self._create_token(TokenType.IDENTIFIER, "method"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.INT_LITERAL, 98),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_postfix()
        
        self.assertEqual(result.method_name, "method")
        self.assertEqual(result.arguments[0].value, 98)

    def test_try_parse_postfix_multiple_method_calls(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "a"),
            self._create_token(TokenType.DOT, "."),
            self._create_token(TokenType.IDENTIFIER, "b"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.DOT, "."),
            self._create_token(TokenType.IDENTIFIER, "c"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_postfix()
        
        self.assertIsInstance(result, MethodCallExpression)
        self.assertEqual(result.method_name, "c")
        self.assertIsInstance(result.object_expr, MethodCallExpression)
        self.assertEqual(result.object_expr.method_name, "b")
        self.assertIsInstance(result.object_expr.object_expr, IdentifierExpression)
        self.assertEqual(result.object_expr.object_expr.name, "a")

    def test_try_parse_postfix_chained_access(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "a"),
            self._create_token(TokenType.DOT, "."),
            self._create_token(TokenType.IDENTIFIER, "b"),
            self._create_token(TokenType.DOT, "."),
            self._create_token(TokenType.IDENTIFIER, "c"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_postfix()
        
        self.assertEqual(result.method_name, "c")
        self.assertEqual(result.object_expr.property_name, "b")
        self.assertEqual(result.object_expr.object_expr.name, "a")

    def test_try_parse_postfix_missing_identifier_after_dot(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "object"),
            self._create_token(TokenType.DOT, "."),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_postfix", "Expected property or method name after '.'.")

    def test_try_parse_postfix_missing_rparen_in_method(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "object"),
            self._create_token(TokenType.DOT, "."),
            self._create_token(TokenType.IDENTIFIER, "method"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_postfix", "Expected ')' after method 'method' arguments.")

    # =========================================================================
    # TESTS FOR: _try_parse_base_expr
    # =========================================================================

    def test_try_parse_base_expr_routes_correctly(self):
        parser_lit, _ = self._create_parser([self._create_token(TokenType.INT_LITERAL, 99), self._create_token(TokenType.EOF)])
        self.assertIsInstance(parser_lit._try_parse_base_expr(), IntLiteralExpression)

        parser_paren, _ = self._create_parser([
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.INT_LITERAL, 99),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.EOF)
        ])
        self.assertIsInstance(parser_paren._try_parse_base_expr(), IntLiteralExpression)

        parser_type, _ = self._create_parser([
            self._create_token(TokenType.ERROR, "Error"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.EOF)
        ])
        self.assertIsInstance(parser_type._try_parse_base_expr(), TypeInstantiationExpression)

        parser_id, _ = self._create_parser([self._create_token(TokenType.IDENTIFIER, "my_var"), self._create_token(TokenType.EOF)])
        self.assertIsInstance(parser_id._try_parse_base_expr(), IdentifierExpression)

    def test_try_parse_base_expr_returns_none(self):
        tokens = [self._create_token(TokenType.PLUS, "+"), self._create_token(TokenType.EOF)]
        self._assert_returns_none(tokens, "_try_parse_base_expr", TokenType.PLUS)

    # =========================================================================
    # TESTS FOR: _try_parse_parenthesized_expression
    # =========================================================================

    def test_try_parse_parenthesized_expression_returns_none(self):
        tokens = [self._create_token(TokenType.INT_LITERAL, 444), self._create_token(TokenType.EOF)]
        self._assert_returns_none(tokens, "_try_parse_parenthesized_expression", TokenType.INT_LITERAL)

    def test_try_parse_parenthesized_expression_valid(self):
        tokens = [
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.INT_LITERAL, 612),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_parenthesized_expression()
        self.assertEqual(result.value, 612)

    def test_try_parse_parenthesized_expression_missing_rparen(self):
        tokens = [
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.INT_LITERAL, 20),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_parenthesized_expression", "Expected ')'")

    # =========================================================================
    # TESTS FOR: _try_parse_identifier_or_call
    # =========================================================================

    def test_try_parse_identifier_or_call_returns_none(self):
        tokens = [self._create_token(TokenType.INT_LITERAL, 42), self._create_token(TokenType.EOF)]
        self._assert_returns_none(tokens, "_try_parse_identifier_or_call", TokenType.INT_LITERAL)

    def test_try_parse_identifier_or_call_identifier_only(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "my_var"),
            self._create_token(TokenType.DOT, "."), 
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_identifier_or_call()
        self.assertEqual(result.name, "my_var")

    def test_try_parse_identifier_or_call_empty_args(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "my_func"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_identifier_or_call()
        self.assertEqual(result.callee.name, "my_func")
        self.assertEqual(len(result.arguments), 0)

    def test_try_parse_identifier_or_call_with_args(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "print"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.INT_LITERAL, 42),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_identifier_or_call()
        self.assertEqual(result.arguments[0].value, 42)

    def test_try_parse_identifier_or_call_missing_rparen(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "foo"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.INT_LITERAL, 1),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_identifier_or_call", "Expected ')' after arguments for function 'foo'.")

    # =========================================================================
    # TESTS FOR: _try_parse_type_instantiation
    # =========================================================================

    def test_try_parse_type_instantiation_no_args(self):
        tokens = [
            self._create_token(TokenType.ERROR, "Error"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_type_instantiation()
        self.assertEqual(result.type_keyword, "Error")

    def test_try_parse_type_instantiation_with_args(self):
        tokens = [
            self._create_token(TokenType.FILESET, "Fileset"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.STRING_LITERAL, "data"),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_type_instantiation()
        self.assertEqual(result.arguments[0].value, "data")

    def test_try_parse_type_instantiation_returns_none(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "my_func"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_returns_none(tokens, "_try_parse_type_instantiation", TokenType.IDENTIFIER)

    def test_try_parse_type_instantiation_missing_lparen(self):
        tokens = [
            self._create_token(TokenType.INT, "int"),
            self._create_token(TokenType.INT_LITERAL, 42),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_type_instantiation", "Expected '(' after type keyword 'int'.")

    def test_try_parse_type_instantiation_missing_rparen(self):
        tokens = [
            self._create_token(TokenType.FLOAT, "float"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.FLOAT_LITERAL, 3.14),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_type_instantiation", "Expected ')' after arguments for 'float'.")

    # =========================================================================
    # TESTS FOR: _try_parse_arguments
    # =========================================================================

    def test_try_parse_arguments_empty(self):
        tokens = [self._create_token(TokenType.RPAREN, ")"), self._create_token(TokenType.EOF)]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_arguments()
        self.assertEqual(result, [])

    def test_try_parse_arguments_single(self):
        tokens = [
            self._create_token(TokenType.INT_LITERAL, 42),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_arguments()
        self.assertEqual(result[0].value, 42)

    def test_try_parse_arguments_multiple(self):
        tokens = [
            self._create_token(TokenType.INT_LITERAL, 1),
            self._create_token(TokenType.COMMA, ","),
            self._create_token(TokenType.INT_LITERAL, 2),
            self._create_token(TokenType.COMMA, ","),
            self._create_token(TokenType.INT_LITERAL, 3),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_arguments()
        self.assertEqual(len(result), 3)

    def test_try_parse_arguments_missing_expression_after_comma(self):
        tokens = [
            self._create_token(TokenType.INT_LITERAL, 1),
            self._create_token(TokenType.COMMA, ","),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_arguments", "Expected expression after ','.")

    def test_try_parse_arguments_missing_comma_stops_parsing(self):
        tokens = [
            self._create_token(TokenType.INT_LITERAL, 1),
            self._create_token(TokenType.INT_LITERAL, 2),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_arguments()
        self.assertEqual(len(result), 1)
        self.assertEqual(parser._current_token.value, 2)

    def test_try_parse_arguments_complex_expression(self):
        tokens = [
            self._create_token(TokenType.INT_LITERAL, 1),
            self._create_token(TokenType.PLUS, "+"),
            self._create_token(TokenType.INT_LITERAL, 2),
            self._create_token(TokenType.COMMA, ","),
            self._create_token(TokenType.IDENTIFIER, "variable"),
            self._create_token(TokenType.DOT, "."),
            self._create_token(TokenType.IDENTIFIER, "method"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.IDENTIFIER, "x"),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_arguments()
        self.assertEqual(len(result), 2)
        self.assertEqual(result[1].method_name, "method")

    # =========================================================================
    # TESTS FOR: _try_parse_literal
    # =========================================================================

    def _assert_literal_parsing(self, token_type: TokenType, token_value, expected_class, expected_ast_value):
        tokens = [self._create_token(token_type, token_value), self._create_token(TokenType.EOF)]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_literal()
        self.assertIsInstance(result, expected_class)
        self.assertEqual(result.value, expected_ast_value)

    def test_try_parse_literal_all_types(self):
        self._assert_literal_parsing(TokenType.INT_LITERAL, 42, IntLiteralExpression, 42)
        self._assert_literal_parsing(TokenType.FLOAT_LITERAL, 3.1415, FloatLiteralExpression, 3.1415)
        self._assert_literal_parsing(TokenType.STRING_LITERAL, "hello", StringLiteralExpression, "hello")
        self._assert_literal_parsing(TokenType.TRUE, True, BoolLiteralExpression, True)
        self._assert_literal_parsing(TokenType.FALSE, False, BoolLiteralExpression, False)

    def test_try_parse_literal_returns_none_for_non_literal(self):
        tokens = [self._create_token(TokenType.IDENTIFIER, "my_variable"), self._create_token(TokenType.EOF)]
        self._assert_returns_none(tokens, "_try_parse_literal", TokenType.IDENTIFIER)

if __name__ == '__main__':
    unittest.main()