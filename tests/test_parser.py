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
    # TESTS FOR: _try_parse_unary
    # =========================================================================

    def test_try_parse_unary_no_operator(self):
        """Test parsing an expression without any unary operators."""
        tokens = [
            self._create_token(TokenType.TRUE, True),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        
        result = parser._try_parse_unary()
        
        self.assertIsInstance(result, BoolLiteralExpression)
        self.assertEqual(result.value, True)
        self.assertEqual(parser._current_token.type, TokenType.EOF)

    def test_try_parse_unary_single_minus(self):
        """Test parsing a single arithmetic negation."""
        # -41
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
        self.assertEqual(parser._current_token.type, TokenType.EOF)

    def test_try_parse_unary_single_not(self):
        """Test parsing a single logical negation."""
        # !true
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
        self.assertEqual(parser._current_token.type, TokenType.EOF)

    def test_try_parse_unary_multiple_operators(self):
        """Test parsing chained unary operators using recursion (e.g., '!!true')."""
        tokens = [
            self._create_token(TokenType.NOT, "!"),
            self._create_token(TokenType.NOT, "!"),
            self._create_token(TokenType.TRUE, True),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        
        result = parser._try_parse_unary()
        
        # outer negation
        self.assertIsInstance(result, LogicalNotExpression)
        
        # inner negation
        inner_not = result.operand
        self.assertIsInstance(inner_not, LogicalNotExpression)
        
        # base expression
        self.assertIsInstance(inner_not.operand, BoolLiteralExpression)
        self.assertTrue(inner_not.operand.value)

    def test_try_parse_unary_mixed_operators(self):
        """Test parsing chained unary operators of different types (e.g., '!-42')."""
        tokens = [
            self._create_token(TokenType.NOT, "!"),
            self._create_token(TokenType.MINUS, "-"),
            self._create_token(TokenType.INT_LITERAL, 997),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        
        result = parser._try_parse_unary()
        
        # outer operator should be logical NOT
        self.assertIsInstance(result, LogicalNotExpression)
        
        # inner operator should be arithmetic MINUS
        inner_minus = result.operand
        self.assertIsInstance(inner_minus, ArithmeticNegationExpression)
        
        # base expression should be the integer 997
        self.assertIsInstance(inner_minus.operand, IntLiteralExpression)
        self.assertEqual(inner_minus.operand.value, 997)

    def test_try_parse_unary_missing_expression(self):
        """Test that a missing expression after a unary operator raises a fatal syntax error."""
        tokens = [
            self._create_token(TokenType.MINUS, "-"),
            self._create_token(TokenType.EOF)
        ]
        parser, error_handler = self._create_parser(tokens)
        
        with self.assertRaisesRegex(Exception, "Compilation aborted due to syntax errors."):
            parser._try_parse_unary()
            
        self.assertTrue(error_handler.has_errors())
        self.assertIn("Expected expression after '-'.", error_handler.errors[0])

    # =========================================================================
    # TESTS FOR: _try_parse_cast
    # =========================================================================

    def test_try_parse_cast_returns_none(self):
        """Test that it returns None if there is no valid postfix expression."""
        tokens = [
            self._create_token(TokenType.SEMICOLON, ";"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        
        result = parser._try_parse_cast()
        
        self.assertIsNone(result)
        self.assertEqual(parser._current_token.type, TokenType.SEMICOLON)

    def test_try_parse_cast_no_cast(self):
        """Test parsing an expression without any 'as' keyword."""
        tokens = [
            self._create_token(TokenType.STRING_LITERAL, "32190"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        
        result = parser._try_parse_cast()
        
        self.assertIsInstance(result, StringLiteralExpression)
        self.assertEqual(result.value, "32190")
        self.assertEqual(parser._current_token.type, TokenType.EOF)

    def test_try_parse_cast_single(self):
        """Test parsing a single cast expression."""
        tokens = [
            self._create_token(TokenType.INT_LITERAL, 918),
            self._create_token(TokenType.AS, "as"),
            self._create_token(TokenType.FLOAT, "float"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        
        result = parser._try_parse_cast()
        
        self.assertIsInstance(result, CastExpression)
        
        self.assertIsInstance(result.operand, IntLiteralExpression)
        self.assertEqual(result.operand.value, 918)
        
        self.assertEqual(result.target_type, "float")
        
        self.assertEqual(parser._current_token.type, TokenType.EOF)

    def test_try_parse_cast_multiple(self):
        """Test parsing chained cast expressions."""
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
        
        # outer cast should be '... as int'
        self.assertIsInstance(result, CastExpression)
        self.assertEqual(result.target_type, "int")
        
        # inner cast should be '... as float'
        inner_cast = result.operand
        self.assertIsInstance(inner_cast, CastExpression)
        self.assertEqual(inner_cast.target_type, "float")
        
        # base expression should be the string
        self.assertIsInstance(inner_cast.operand, StringLiteralExpression)
        self.assertEqual(inner_cast.operand.value, "500.2")

    def test_try_parse_cast_missing_type(self):
        """Test that a missing type after 'as' raises a fatal syntax error."""
        tokens = [
            self._create_token(TokenType.INT_LITERAL, 11),
            self._create_token(TokenType.AS, "as"),
            self._create_token(TokenType.EOF)
        ]
        parser, error_handler = self._create_parser(tokens)
        
        with self.assertRaisesRegex(Exception, "Compilation aborted due to syntax errors."):
            parser._try_parse_cast()
            
        self.assertTrue(error_handler.has_errors())
        self.assertIn("Expected type after 'as'.", error_handler.errors[0])

    # =========================================================================
    # TESTS FOR: _try_parse_postfix
    # =========================================================================

    def test_try_parse_postfix_returns_none_if_no_base_expr(self):
        """Test that it returns None if base_expr cannot be parsed."""
        tokens = [
            self._create_token(TokenType.PLUS, "+"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        
        result = parser._try_parse_postfix()
        
        self.assertIsNone(result)
        self.assertEqual(parser._current_token.type, TokenType.PLUS)

    def test_try_parse_postfix_base_expr_only(self):
        """Test parsing only a base expression without any dots."""
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "my_var"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        
        result = parser._try_parse_postfix()
        
        self.assertIsInstance(result, IdentifierExpression)
        self.assertEqual(result.name, "my_var")
        self.assertEqual(parser._current_token.type, TokenType.EOF)

    def test_try_parse_postfix_single_property_access(self):
        """Test parsing a single property access."""
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "object"),
            self._create_token(TokenType.DOT, "."),
            self._create_token(TokenType.IDENTIFIER, "prop"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        
        result = parser._try_parse_postfix()
        
        self.assertIsInstance(result, PropertyAccessExpression)
        self.assertEqual(result.property_name, "prop")
        
        self.assertIsInstance(result.object_expr, IdentifierExpression)
        self.assertEqual(result.object_expr.name, "object")
        
        self.assertEqual(parser._current_token.type, TokenType.EOF)

    def test_try_parse_postfix_multiple_property_access(self):
        """Test parsing multiple property accesses in a row."""
        # a.b.c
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
        
        # outer expression should be '.c'
        self.assertIsInstance(result, PropertyAccessExpression)
        self.assertEqual(result.property_name, "c")
        
        # inner expression should be '.b'
        inner_prop = result.object_expr
        self.assertIsInstance(inner_prop, PropertyAccessExpression)
        self.assertEqual(inner_prop.property_name, "b")
        
        # base expression should be 'a'
        inner_base = inner_prop.object_expr
        self.assertIsInstance(inner_base, IdentifierExpression)
        self.assertEqual(inner_base.name, "a")

    def test_try_parse_postfix_method_call_empty_args(self):
        """Test parsing a method call with no arguments."""
        # object.method()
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
        self.assertEqual(result.object_expr.name, "object")
        
        self.assertEqual(parser._current_token.type, TokenType.EOF)

    def test_try_parse_postfix_method_call_with_args(self):
        """Test parsing a method call with arguments."""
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
        
        self.assertIsInstance(result, MethodCallExpression)
        self.assertEqual(result.method_name, "method")
        self.assertEqual(len(result.arguments), 1)
        self.assertIsInstance(result.arguments[0], IntLiteralExpression)
        self.assertEqual(result.arguments[0].value, 98)

    def test_try_parse_postfix_multiple_method_calls(self):
        """Test parsing consecutive method calls."""
        # a.b().c()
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
        
        # outer expression should be method call 'c()'
        self.assertIsInstance(result, MethodCallExpression)
        self.assertEqual(result.method_name, "c")
        self.assertEqual(len(result.arguments), 0)
        
        # inner expression should be method call 'b()'
        inner_method = result.object_expr
        self.assertIsInstance(inner_method, MethodCallExpression)
        self.assertEqual(inner_method.method_name, "b")
        self.assertEqual(len(inner_method.arguments), 0)
        
        # base expression should be 'a'
        inner_base = inner_method.object_expr
        self.assertIsInstance(inner_base, IdentifierExpression)
        self.assertEqual(inner_base.name, "a")

    def test_try_parse_postfix_chained_access(self):
        """Test parsing chained property and method accesses."""
        # a.b.c()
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
        
        self.assertIsInstance(result, MethodCallExpression)
        self.assertEqual(result.method_name, "c")
        
        inner_prop = result.object_expr
        self.assertIsInstance(inner_prop, PropertyAccessExpression)
        self.assertEqual(inner_prop.property_name, "b")
        
        inner_base = inner_prop.object_expr
        self.assertIsInstance(inner_base, IdentifierExpression)
        self.assertEqual(inner_base.name, "a")

    def test_try_parse_postfix_missing_identifier_after_dot(self):
        """Test that a missing identifier after '.' raises a fatal syntax error."""
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "object"),
            self._create_token(TokenType.DOT, "."),
            self._create_token(TokenType.EOF)
        ]
        parser, error_handler = self._create_parser(tokens)
        
        with self.assertRaisesRegex(Exception, "Compilation aborted due to syntax errors."):
            parser._try_parse_postfix()
            
        self.assertTrue(error_handler.has_errors())
        self.assertIn("Expected property or method name after '.'.", error_handler.errors[0])

    def test_try_parse_postfix_missing_rparen_in_method(self):
        """Test that a missing ')' in a method call raises a fatal syntax error."""
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "object"),
            self._create_token(TokenType.DOT, "."),
            self._create_token(TokenType.IDENTIFIER, "method"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.EOF)
        ]
        parser, error_handler = self._create_parser(tokens)
        
        with self.assertRaisesRegex(Exception, "Compilation aborted due to syntax errors."):
            parser._try_parse_postfix()
            
        self.assertTrue(error_handler.has_errors())
        self.assertIn("Expected ')' after method 'method' arguments.", error_handler.errors[0])

    # =========================================================================
    # TESTS FOR: _try_parse_base_expr
    # =========================================================================

    def test_try_parse_base_expr_routes_correctly(self):
        """Test that base_expr correctly routes to literal, parenthesized, type instantiation, and identifier."""
        
        parser_lit, _ = self._create_parser([
            self._create_token(TokenType.INT_LITERAL, 99),
            self._create_token(TokenType.EOF)
        ])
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

        parser_id, _ = self._create_parser([
            self._create_token(TokenType.IDENTIFIER, "my_var"),
            self._create_token(TokenType.EOF)
        ])
        self.assertIsInstance(parser_id._try_parse_base_expr(), IdentifierExpression)

    def test_try_parse_base_expr_returns_none(self):
        """Test that base_expr returns None when no alternatives match."""
        tokens = [
            self._create_token(TokenType.PLUS, "+"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        
        result = parser._try_parse_base_expr()
        
        self.assertIsNone(result)
        self.assertEqual(parser._current_token.type, TokenType.PLUS)

    # =========================================================================
    # TESTS FOR: _try_parse_parenthesized_expression
    # =========================================================================

    def test_try_parse_parenthesized_expression_returns_none(self):
        tokens = [
            self._create_token(TokenType.INT_LITERAL, 444),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        
        result = parser._try_parse_parenthesized_expression()
        
        self.assertIsNone(result)
        self.assertEqual(parser._current_token.type, TokenType.INT_LITERAL)

    def test_try_parse_parenthesized_expression_valid(self):
        tokens = [
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.INT_LITERAL, 612),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        
        result = parser._try_parse_parenthesized_expression()
        
        self.assertIsInstance(result, IntLiteralExpression)
        self.assertEqual(result.value, 612)
        self.assertEqual(parser._current_token.type, TokenType.EOF)

    def test_try_parse_parenthesized_expression_missing_rparen(self):
        """Test that missing a closing parenthesis raises an exception."""
        tokens = [
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.INT_LITERAL, 20),
            self._create_token(TokenType.EOF)
        ]
        parser, error_handler = self._create_parser(tokens)
        
        with self.assertRaisesRegex(Exception, "Compilation aborted due to syntax errors."):
            parser._try_parse_parenthesized_expression()
            
        self.assertTrue(error_handler.has_errors())
        self.assertIn("Expected ')'", error_handler.errors[0])

    # =========================================================================
    # TESTS FOR: _try_parse_identifier_or_call
    # =========================================================================

    def test_try_parse_identifier_or_call_returns_none(self):
        """Test that it returns None when the token is not an identifier."""
        tokens = [
            self._create_token(TokenType.INT_LITERAL, 42),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        
        result = parser._try_parse_identifier_or_call()
        
        self.assertIsNone(result)
        self.assertEqual(parser._current_token.type, TokenType.INT_LITERAL)

    def test_try_parse_identifier_or_call_identifier_only(self):
        """Test parsing a simple identifier (variable access)."""
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "my_var"),
            self._create_token(TokenType.DOT, "."), 
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        
        result = parser._try_parse_identifier_or_call()
        
        self.assertIsInstance(result, IdentifierExpression)
        self.assertEqual(result.name, "my_var")
        self.assertEqual(parser._current_token.type, TokenType.DOT)

    def test_try_parse_identifier_or_call_empty_args(self):
        """Test parsing a function call with no arguments."""
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "my_func"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        
        result = parser._try_parse_identifier_or_call()
        
        self.assertIsInstance(result, FunctionCallExpression)
        self.assertIsInstance(result.callee, IdentifierExpression)
        self.assertEqual(result.callee.name, "my_func")
        self.assertEqual(len(result.arguments), 0)
        self.assertEqual(parser._current_token.type, TokenType.EOF)

    def test_try_parse_identifier_or_call_with_args(self):
        """Test parsing a function call with arguments."""
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "print"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.INT_LITERAL, 42),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        
        result = parser._try_parse_identifier_or_call()
        
        self.assertIsInstance(result, FunctionCallExpression)
        self.assertIsInstance(result.callee, IdentifierExpression)
        self.assertEqual(result.callee.name, "print")
        self.assertEqual(len(result.arguments), 1)
        
        self.assertIsInstance(result.arguments[0], IntLiteralExpression)
        self.assertEqual(result.arguments[0].value, 42)
        
        self.assertEqual(parser._current_token.type, TokenType.EOF)

    def test_try_parse_identifier_or_call_missing_rparen(self):
        """Test that missing ')' after function arguments raises a syntax error."""
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "foo"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.INT_LITERAL, 1),
            self._create_token(TokenType.EOF)
        ]
        parser, error_handler = self._create_parser(tokens)
        
        with self.assertRaisesRegex(Exception, "Compilation aborted due to syntax errors."):
            parser._try_parse_identifier_or_call()
            
        self.assertTrue(error_handler.has_errors())
        self.assertIn("Expected ')' after arguments for function 'foo'.", error_handler.errors[0])

    # =========================================================================
    # TESTS FOR: _try_parse_type_instantiation
    # =========================================================================

    def test_try_parse_type_instantiation_no_args(self):
        """Test parsing a type instantiation with no arguments."""
        # Error()
        tokens = [
            self._create_token(TokenType.ERROR, "Error"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        
        result = parser._try_parse_type_instantiation()
        
        self.assertIsInstance(result, TypeInstantiationExpression)
        self.assertEqual(result.type_keyword, "Error")
        self.assertEqual(len(result.arguments), 0)
        self.assertEqual(parser._current_token.type, TokenType.EOF)

    def test_try_parse_type_instantiation_with_args(self):
        """Test parsing a type instantiation with arguments."""
        # Fileset("data")
        tokens = [
            self._create_token(TokenType.FILESET, "Fileset"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.STRING_LITERAL, "data"),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        
        result = parser._try_parse_type_instantiation()
        
        self.assertIsInstance(result, TypeInstantiationExpression)
        self.assertEqual(result.type_keyword, "Fileset")
        self.assertEqual(len(result.arguments), 1)
        self.assertIsInstance(result.arguments[0], StringLiteralExpression)
        self.assertEqual(result.arguments[0].value, "data")
        self.assertEqual(parser._current_token.type, TokenType.EOF)

    def test_try_parse_type_instantiation_returns_none(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "my_func"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        
        result = parser._try_parse_type_instantiation()
        
        self.assertIsNone(result)
        self.assertEqual(parser._current_token.type, TokenType.IDENTIFIER)

    def test_try_parse_type_instantiation_missing_lparen(self):
        """Test that missing '(' raises a syntax error."""
        tokens = [
            self._create_token(TokenType.INT, "int"),
            self._create_token(TokenType.INT_LITERAL, 42),
            self._create_token(TokenType.EOF)
        ]
        parser, error_handler = self._create_parser(tokens)
        
        with self.assertRaisesRegex(Exception, "Compilation aborted due to syntax errors."):
            parser._try_parse_type_instantiation()
            
        self.assertTrue(error_handler.has_errors())
        self.assertIn("Expected '(' after type keyword 'int'.", error_handler.errors[0])

    def test_try_parse_type_instantiation_missing_rparen(self):
        """Test that missing ')' raises a syntax error."""
        tokens = [
            self._create_token(TokenType.FLOAT, "float"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.FLOAT_LITERAL, 3.14),
            self._create_token(TokenType.EOF)
        ]
        parser, error_handler = self._create_parser(tokens)
        
        with self.assertRaisesRegex(Exception, "Compilation aborted due to syntax errors."):
            parser._try_parse_type_instantiation()
            
        self.assertTrue(error_handler.has_errors())
        self.assertIn("Expected ')' after arguments for 'float'.", error_handler.errors[0])

    # =========================================================================
    # TESTS FOR: _try_parse_arguments
    # =========================================================================

    def test_try_parse_arguments_empty(self):
        """Test parsing an empty list of arguments."""
        tokens = [
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        
        result = parser._try_parse_arguments()
        
        self.assertEqual(result, [])
        self.assertEqual(parser._current_token.type, TokenType.RPAREN)

    def test_try_parse_arguments_single(self):
        """Test parsing a single argument without any commas."""
        tokens = [
            self._create_token(TokenType.INT_LITERAL, 42),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        
        result = parser._try_parse_arguments()
        
        self.assertEqual(len(result), 1)
        self.assertIsInstance(result[0], IntLiteralExpression)
        self.assertEqual(result[0].value, 42)
        self.assertEqual(parser._current_token.type, TokenType.RPAREN)

    def test_try_parse_arguments_multiple(self):
        """Test parsing multiple comma-separated arguments."""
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
        self.assertEqual(result[0].value, 1)
        self.assertEqual(result[1].value, 2)
        self.assertEqual(result[2].value, 3)
        self.assertEqual(parser._current_token.type, TokenType.RPAREN)

    def test_try_parse_arguments_missing_expression_after_comma(self):
        """Test that a missing expression after a comma raises a fatal syntax error."""
        tokens = [
            self._create_token(TokenType.INT_LITERAL, 1),
            self._create_token(TokenType.COMMA, ","),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.EOF)
        ]
        parser, error_handler = self._create_parser(tokens)
        
        with self.assertRaisesRegex(Exception, "Compilation aborted due to syntax errors."):
            parser._try_parse_arguments()
            
        self.assertTrue(error_handler.has_errors())
        error_msg = error_handler.errors[0]
        self.assertIn("Expected expression after ','.", error_msg)

    def test_try_parse_arguments_missing_comma_stops_parsing(self):
        """Test that missing a comma stops the argument collection, leaving the next token unconsumed."""
        # foo(1 2)" -> no comma between arguments
        tokens = [
            self._create_token(TokenType.INT_LITERAL, 1),
            self._create_token(TokenType.INT_LITERAL, 2),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        
        result = parser._try_parse_arguments()
        
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].value, 1)
        
        self.assertEqual(parser._current_token.type, TokenType.INT_LITERAL)
        self.assertEqual(parser._current_token.value, 2)

    def test_try_parse_arguments_complex_expression(self):
        """Test parsing arguments that are complex expressions."""
        tokens = [
            # 1 + 2
            self._create_token(TokenType.INT_LITERAL, 1),
            self._create_token(TokenType.PLUS, "+"),
            self._create_token(TokenType.INT_LITERAL, 2),
            
            self._create_token(TokenType.COMMA, ","),
            
            # variable.method(x)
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
        
        # first argument: AdditionExpression
        self.assertIsInstance(result[0], AdditionExpression)
        self.assertEqual(result[0].left.value, 1)
        self.assertEqual(result[0].right.value, 2)
        
        # class MethodCallExpression(Expression):
        #    position: Position; object_expr: Expression; method_name: str; arguments: List[Expression]

        # second argument: MethodCallExpression
        self.assertIsInstance(result[1], MethodCallExpression)
        self.assertEqual(result[1].method_name, "method")
        
        # verify the object being called (variable)
        self.assertIsInstance(result[1].object_expr, IdentifierExpression)
        self.assertEqual(result[1].object_expr.name, "variable")
        
        # verify the argument inside the method call (x)
        self.assertEqual(len(result[1].arguments), 1)
        self.assertIsInstance(result[1].arguments[0], IdentifierExpression)
        self.assertEqual(result[1].arguments[0].name, "x")
        
        self.assertEqual(parser._current_token.type, TokenType.RPAREN)

    # =========================================================================
    # TESTS FOR: _try_parse_literal
    # =========================================================================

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