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

    def _create_parser(self, tokens: list[Token]) -> tuple[Parser, ErrorHandler]:
        lexer = MockLexer(tokens)
        error_handler = ErrorHandler()
        parser = Parser(lexer, error_handler)
        return parser, error_handler

    def _create_token(self, token_type: TokenType, value: any = "") -> Token:
        return Token(type=token_type, value=value, line=1, column=1, offset=0)

    # =========================================================================
    # TESTS FOR: parse_program
    # =========================================================================

    def test_parse_program_empty(self):
        tokens = [self._create_token(TokenType.EOF)]
        parser, error_handler = self._create_parser(tokens)
        result = parser.parse_program()
        
        self.assertIsInstance(result, Program)
        self.assertEqual(len(result.functions), 0)
        self.assertEqual(len(result.enums), 0)
        self.assertFalse(error_handler.has_errors())

    def test_parse_program_valid_declarations(self):
        tokens = [
            # enum Status { OK }
            self._create_token(TokenType.ENUM, "enum"),
            self._create_token(TokenType.IDENTIFIER, "Status"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.IDENTIFIER, "OK"),
            self._create_token(TokenType.RBRACE, "}"),
            
            # main() { }
            self._create_token(TokenType.IDENTIFIER, "main"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        parser, error_handler = self._create_parser(tokens)
        result = parser.parse_program()
        
        self.assertIn("Status", result.enums)
        self.assertIn("main", result.functions)
        self.assertFalse(error_handler.has_errors())

    def test_parse_program_redefinition_non_fatal_error(self):
        tokens = [
            # func1() { }
            self._create_token(TokenType.IDENTIFIER, "func1"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            
            # func1() { }
            self._create_token(TokenType.IDENTIFIER, "func1"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        parser, error_handler = self._create_parser(tokens)
        result = parser.parse_program()
        self.assertEqual(len(result.functions), 1)
        self.assertIn("func1", result.functions)
        self.assertTrue(error_handler.has_errors())
        self.assertIn("Redefinition of identifier 'func1'.", error_handler.errors[0])

    def test_parse_program_garbage_at_global_scope(self):
        tokens = [
            self._create_token(TokenType.STRING_LITERAL, "random_str"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "parse_program", "Global declaration (function or enum) expected, but got 'random_str'.")

    # =========================================================================
    # TESTS FOR: _try_parse_global_declaration
    # =========================================================================

    def test_try_parse_global_declaration_returns_none(self):
        tokens = [self._create_token(TokenType.FLOAT_LITERAL, 0.0), self._create_token(TokenType.EOF)]
        parser, _ = self._create_parser(tokens)
        functions, enums = {}, {}
        result = parser._try_parse_global_declaration(functions, enums)
        self.assertIsNone(result)
        self.assertEqual(parser._current_token.type, TokenType.FLOAT_LITERAL)

    def test_try_parse_global_declaration_routes_to_enum(self):
        tokens = [
            self._create_token(TokenType.ENUM, "enum"),
            self._create_token(TokenType.IDENTIFIER, "Direction"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.IDENTIFIER, "UP"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        functions, enums = {}, {}
        result = parser._try_parse_global_declaration(functions, enums)
        self.assertIsInstance(result, EnumDeclaration)
        self.assertEqual(result.name, "Direction")
        self.assertIn("Direction", enums)

    def test_try_parse_global_declaration_routes_to_function(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "main"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        functions, enums = {}, {}
        result = parser._try_parse_global_declaration(functions, enums)
        self.assertIsInstance(result, FunctionDeclaration)
        self.assertEqual(result.name, "main")
        self.assertIn("main", functions)

    # =========================================================================
    # TESTS FOR: _try_parse_enum_def
    # =========================================================================

    def test_try_parse_enum_def_returns_none(self):
        tokens = [self._create_token(TokenType.IDENTIFIER, "not_enum"), self._create_token(TokenType.EOF)]
        self._assert_returns_none(tokens, "_try_parse_enum_def", TokenType.IDENTIFIER)

    def test_try_parse_enum_def_valid_multiple_items(self):
        tokens = [
            self._create_token(TokenType.ENUM, "enum"),
            self._create_token(TokenType.IDENTIFIER, "Color"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.IDENTIFIER, "RED"),
            self._create_token(TokenType.COMMA, ","),
            self._create_token(TokenType.IDENTIFIER, "GREEN"),
            self._create_token(TokenType.ASSIGN, "="),
            self._create_token(TokenType.INT_LITERAL, 2),
            self._create_token(TokenType.COMMA, ","),
            self._create_token(TokenType.IDENTIFIER, "BLUE"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_enum_def()
        
        self.assertIsInstance(result, EnumDeclaration)
        self.assertEqual(result.name, "Color")
        self.assertEqual(len(result.items), 3)
        self.assertEqual(result.items[1].value, 2)

    def test_try_parse_enum_def_single_item(self):
        tokens = [
            self._create_token(TokenType.ENUM, "enum"),
            self._create_token(TokenType.IDENTIFIER, "Status"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.IDENTIFIER, "OK"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_enum_def()
        
        self.assertIsInstance(result, EnumDeclaration)
        self.assertEqual(len(result.items), 1)
        self.assertEqual(result.items[0].name, "OK")

    def test_try_parse_enum_def_empty_error(self):
        tokens = [
            self._create_token(TokenType.ENUM, "enum"),
            self._create_token(TokenType.IDENTIFIER, "Empty"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_enum_def", "Enum must contain at least one item.")

    def test_try_parse_enum_def_missing_name(self):
        tokens = [
            self._create_token(TokenType.ENUM, "enum"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_enum_def", "Expected enum name after 'enum' keyword.")

    def test_try_parse_enum_def_missing_lbrace(self):
        tokens = [
            self._create_token(TokenType.ENUM, "enum"),
            self._create_token(TokenType.IDENTIFIER, "Direction"),
            self._create_token(TokenType.IDENTIFIER, "UP"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_enum_def", "Expected '{' after enum name 'Direction'.")

    def test_try_parse_enum_def_missing_rbrace(self):
        tokens = [
            self._create_token(TokenType.ENUM, "enum"),
            self._create_token(TokenType.IDENTIFIER, "E"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.IDENTIFIER, "A"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_enum_def", "Expected '}' at the end of enum definition.")

    def test_try_parse_enum_def_auto_increment_all(self):
        tokens = [
            self._create_token(TokenType.ENUM, "enum"),
            self._create_token(TokenType.IDENTIFIER, "Color"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.IDENTIFIER, "RED"),
            self._create_token(TokenType.COMMA, ","),
            self._create_token(TokenType.IDENTIFIER, "GREEN"),
            self._create_token(TokenType.COMMA, ","),
            self._create_token(TokenType.IDENTIFIER, "BLUE"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        parser, error_handler = self._create_parser(tokens)
        result = parser._try_parse_enum_def()

        self.assertFalse(error_handler.has_errors())
        self.assertEqual(result.items[0].value, 0)
        self.assertEqual(result.items[1].value, 1)
        self.assertEqual(result.items[2].value, 2)

    def test_try_parse_enum_def_auto_increment_after_explicit(self):
        tokens = [
            self._create_token(TokenType.ENUM, "enum"),
            self._create_token(TokenType.IDENTIFIER, "Color"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.IDENTIFIER, "RED"),
            self._create_token(TokenType.COMMA, ","),
            self._create_token(TokenType.IDENTIFIER, "GREEN"),
            self._create_token(TokenType.ASSIGN, "="),
            self._create_token(TokenType.INT_LITERAL, 10),
            self._create_token(TokenType.COMMA, ","),
            self._create_token(TokenType.IDENTIFIER, "BLUE"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        parser, error_handler = self._create_parser(tokens)
        result = parser._try_parse_enum_def()

        self.assertFalse(error_handler.has_errors())
        self.assertEqual(result.items[0].value, 0)
        self.assertEqual(result.items[1].value, 10)
        self.assertEqual(result.items[2].value, 11)

    def test_try_parse_enum_def_auto_increment_from_explicit_start(self):
        tokens = [
            self._create_token(TokenType.ENUM, "enum"),
            self._create_token(TokenType.IDENTIFIER, "Status"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.IDENTIFIER, "A"),
            self._create_token(TokenType.ASSIGN, "="),
            self._create_token(TokenType.INT_LITERAL, 5),
            self._create_token(TokenType.COMMA, ","),
            self._create_token(TokenType.IDENTIFIER, "B"),
            self._create_token(TokenType.COMMA, ","),
            self._create_token(TokenType.IDENTIFIER, "C"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        parser, error_handler = self._create_parser(tokens)
        result = parser._try_parse_enum_def()

        self.assertFalse(error_handler.has_errors())
        self.assertEqual(result.items[0].value, 5)
        self.assertEqual(result.items[1].value, 6)
        self.assertEqual(result.items[2].value, 7)

    def test_try_parse_enum_def_duplicate_name_error(self):
        tokens = [
            self._create_token(TokenType.ENUM, "enum"),
            self._create_token(TokenType.IDENTIFIER, "Color"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.IDENTIFIER, "RED"),
            self._create_token(TokenType.COMMA, ","),
            self._create_token(TokenType.IDENTIFIER, "RED"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        parser, error_handler = self._create_parser(tokens)
        parser._try_parse_enum_def()

        self.assertTrue(error_handler.has_errors())
        self.assertIn("Duplicate item name 'RED' in enum 'Color'.", error_handler.errors[0])

    def test_try_parse_enum_def_duplicate_explicit_value_error(self):
        tokens = [
            self._create_token(TokenType.ENUM, "enum"),
            self._create_token(TokenType.IDENTIFIER, "Color"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.IDENTIFIER, "RED"),
            self._create_token(TokenType.ASSIGN, "="),
            self._create_token(TokenType.INT_LITERAL, 1),
            self._create_token(TokenType.COMMA, ","),
            self._create_token(TokenType.IDENTIFIER, "GREEN"),
            self._create_token(TokenType.ASSIGN, "="),
            self._create_token(TokenType.INT_LITERAL, 1),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        parser, error_handler = self._create_parser(tokens)
        parser._try_parse_enum_def()

        self.assertTrue(error_handler.has_errors())
        self.assertIn("Duplicate item value 1 in enum 'Color'", error_handler.errors[0])

    def test_try_parse_enum_def_implicit_value_collision_error(self):
        tokens = [
            self._create_token(TokenType.ENUM, "enum"),
            self._create_token(TokenType.IDENTIFIER, "Color"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.IDENTIFIER, "RED"),
            self._create_token(TokenType.COMMA, ","),
            self._create_token(TokenType.IDENTIFIER, "BLUE"),
            self._create_token(TokenType.ASSIGN, "="),
            self._create_token(TokenType.INT_LITERAL, 0),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        parser, error_handler = self._create_parser(tokens)
        parser._try_parse_enum_def()

        self.assertTrue(error_handler.has_errors())
        self.assertIn("Duplicate item value 0 in enum 'Color'", error_handler.errors[0])

    # =========================================================================
    # TESTS FOR: _try_parse_enum_item
    # =========================================================================

    def test_try_parse_enum_item_returns_none(self):
        tokens = [self._create_token(TokenType.INT_LITERAL, 1), self._create_token(TokenType.EOF)]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_enum_item()
        self.assertIsNone(result)
        self.assertEqual(parser._current_token.type, TokenType.INT_LITERAL)

    def test_try_parse_enum_item_simple(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "RED"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_enum_item()

        self.assertIsInstance(result, EnumItem)
        self.assertEqual(result.name, "RED")
        self.assertIsNone(result.value)

    def test_try_parse_enum_item_with_positive_value(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "GREEN"),
            self._create_token(TokenType.ASSIGN, "="),
            self._create_token(TokenType.INT_LITERAL, 10),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_enum_item()

        self.assertEqual(result.name, "GREEN")
        self.assertEqual(result.value, 10)

    def test_try_parse_enum_item_with_negative_value(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "BLUE"),
            self._create_token(TokenType.ASSIGN, "="),
            self._create_token(TokenType.MINUS, "-"),
            self._create_token(TokenType.INT_LITERAL, 5),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_enum_item()

        self.assertEqual(result.name, "BLUE")
        self.assertEqual(result.value, -5)

    def test_try_parse_enum_item_invalid_value_type(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "X"),
            self._create_token(TokenType.ASSIGN, "="),
            self._create_token(TokenType.STRING_LITERAL, "not_an_int"),
            self._create_token(TokenType.EOF)
        ]
        parser, error_handler = self._create_parser(tokens)
        with self.assertRaisesRegex(Exception, "Compilation aborted due to syntax errors."):
            parser._try_parse_enum_item()
        self.assertIn("Enum item value must be an integer literal.", error_handler.errors[0])

    def test_try_parse_enum_item_missing_value_after_assign(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "YELLOW"),
            self._create_token(TokenType.ASSIGN, "="),
            self._create_token(TokenType.EOF)
        ]
        parser, error_handler = self._create_parser(tokens)
        with self.assertRaisesRegex(Exception, "Compilation aborted due to syntax errors."):
            parser._try_parse_enum_item()
        self.assertIn("Enum item value must be an integer literal.", error_handler.errors[0])

    def test_try_parse_enum_item_missing_value_after_minus(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "PURPLE"),
            self._create_token(TokenType.ASSIGN, "="),
            self._create_token(TokenType.MINUS, "-"),
            self._create_token(TokenType.EOF)
        ]
        parser, error_handler = self._create_parser(tokens)
        with self.assertRaisesRegex(Exception, "Compilation aborted due to syntax errors."):
            parser._try_parse_enum_item()
        self.assertIn("Enum item value must be an integer literal.", error_handler.errors[0])

    # =========================================================================
    # TESTS FOR: _try_parse_function_def
    # =========================================================================

    def test_try_parse_function_def_returns_none(self):
        tokens = [self._create_token(TokenType.WHILE, "while"), self._create_token(TokenType.EOF)]
        self._assert_returns_none(tokens, "_try_parse_function_def", TokenType.WHILE)

    def test_try_parse_function_def_simple(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "main"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_function_def()
        
        self.assertIsInstance(result, FunctionDeclaration)
        self.assertEqual(result.name, "main")
        self.assertEqual(len(result.parameters), 0)
        self.assertIsNone(result.return_type)
        self.assertIsInstance(result.body, Block)

    def test_try_parse_function_def_full(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "add"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.IDENTIFIER, "int"),
            self._create_token(TokenType.IDENTIFIER, "a"),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.IDENTIFIER, "int"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_function_def()
        
        self.assertIsInstance(result, FunctionDeclaration)
        self.assertEqual(result.name, "add")
        self.assertEqual(len(result.parameters), 1)
        self.assertEqual(result.parameters[0].name, "a")
        
        self.assertIsInstance(result.return_type, BuiltInTypeNode)
        self.assertEqual(result.return_type.type, BuiltInType.INT)
        
        self.assertIsInstance(result.body, Block)

    def test_try_parse_function_def_missing_lparen(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "my_func"),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_function_def", "Expected '(' after function name 'my_func'.")

    def test_try_parse_function_def_missing_rparen(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "my_func"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_function_def", "Expected ')' after parameters.")

    def test_try_parse_function_def_missing_block(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "my_func"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.IDENTIFIER, "int"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_function_def", "Expected '{' to start body of function 'my_func'.")

    # =========================================================================
    # TESTS FOR: _try_parse_parameters
    # =========================================================================

    def test_try_parse_parameters_empty(self):
        tokens = [self._create_token(TokenType.RPAREN, ")"), self._create_token(TokenType.EOF)]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_parameters()
        
        self.assertIsInstance(result, list)
        self.assertEqual(len(result), 0)

    def test_try_parse_parameters_single(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "int"),
            self._create_token(TokenType.IDENTIFIER, "a"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_parameters()
        
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].name, "a")
        self.assertIsInstance(result[0].type_node, BuiltInTypeNode)
        self.assertEqual(result[0].type_node.type, BuiltInType.INT)

    def test_try_parse_parameters_multiple(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "float"),
            self._create_token(TokenType.IDENTIFIER, "x"),
            self._create_token(TokenType.COMMA, ","),
            self._create_token(TokenType.IDENTIFIER, "bool"),
            self._create_token(TokenType.IDENTIFIER, "flag"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_parameters()
        
        self.assertEqual(len(result), 2)
        self.assertEqual(result[0].name, "x")
        self.assertIsInstance(result[0].type_node, BuiltInTypeNode)
        self.assertEqual(result[0].type_node.type, BuiltInType.FLOAT)
        self.assertEqual(result[1].name, "flag")
        self.assertIsInstance(result[1].type_node, BuiltInTypeNode)
        self.assertEqual(result[1].type_node.type, BuiltInType.BOOL)

    def test_try_parse_parameters_missing_after_comma(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "int"),
            self._create_token(TokenType.IDENTIFIER, "a"),
            self._create_token(TokenType.COMMA, ","),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_parameters", "Expected parameter after ','.")

    # =========================================================================
    # TESTS FOR: _try_parse_single_parameter
    # =========================================================================

    def test_try_parse_single_parameter_returns_none(self):
        tokens = [self._create_token(TokenType.PLUS, "+"), self._create_token(TokenType.EOF)]
        self._assert_returns_none(tokens, "_try_parse_single_parameter", TokenType.PLUS)

    def test_try_parse_single_parameter_simple(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "int"),
            self._create_token(TokenType.IDENTIFIER, "count"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_single_parameter()
        
        self.assertIsInstance(result, Parameter)
        self.assertIsInstance(result.type_node, BuiltInTypeNode)
        self.assertEqual(result.type_node.type, BuiltInType.INT)
        self.assertEqual(result.name, "count")
        self.assertIsNone(result.default_value)

    def test_try_parse_single_parameter_with_default_value(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "string"),
            self._create_token(TokenType.IDENTIFIER, "text"),
            self._create_token(TokenType.ASSIGN, "="),
            self._create_token(TokenType.STRING_LITERAL, "abc"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_single_parameter()
        
        self.assertIsInstance(result, Parameter)
        self.assertIsInstance(result.type_node, BuiltInTypeNode)
        self.assertEqual(result.type_node.type, BuiltInType.STRING)
        self.assertEqual(result.name, "text")
        self.assertIsInstance(result.default_value, StringLiteralExpression)
        self.assertEqual(result.default_value.value, "abc")

    def test_try_parse_single_parameter_missing_name(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "float"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_single_parameter", "Expected parameter name.")

    def test_try_parse_single_parameter_missing_default_expression(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "bool"),
            self._create_token(TokenType.IDENTIFIER, "flag"),
            self._create_token(TokenType.ASSIGN, "="),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_single_parameter", "Expected expression after '=' for default parameter value.")

    # =========================================================================
    # TESTS FOR: _try_parse_type_node
    # =========================================================================

    def test_try_parse_type_node_returns_none(self):
        tokens = [self._create_token(TokenType.PLUS, "+"), self._create_token(TokenType.EOF)]
        self._assert_returns_none(tokens, "_try_parse_type_node", TokenType.PLUS)

    def test_try_parse_type_node_built_in(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "int"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_type_node()
        self.assertIsInstance(result, BuiltInTypeNode)
        self.assertEqual(result.type, BuiltInType.INT)
        self.assertEqual(parser._current_token.type, TokenType.EOF)

    def test_try_parse_type_node_custom_identifier(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "MyEnum"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_type_node()

        self.assertIsInstance(result, CustomTypeNode)
        self.assertEqual(result.name, "MyEnum")
        self.assertEqual(parser._current_token.type, TokenType.EOF)

    # =========================================================================
    # TESTS FOR: _try_parse_block
    # =========================================================================

    def test_try_parse_block_returns_none(self):
        tokens = [self._create_token(TokenType.IDENTIFIER, "x"), self._create_token(TokenType.EOF)]
        self._assert_returns_none(tokens, "_try_parse_block", TokenType.IDENTIFIER)

    def test_try_parse_block_empty(self):
        tokens = [
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_block()
        
        self.assertIsInstance(result, Block)
        self.assertEqual(len(result.statements), 0)

    def test_try_parse_block_with_statements(self):
        tokens = [
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.BREAK, "break"),
            self._create_token(TokenType.SEMICOLON, ";"),
            self._create_token(TokenType.CONTINUE, "continue"),
            self._create_token(TokenType.SEMICOLON, ";"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_block()
        
        self.assertIsInstance(result, Block)
        self.assertEqual(len(result.statements), 2)
        self.assertIsInstance(result.statements[0], BreakStatement)
        self.assertIsInstance(result.statements[1], ContinueStatement)

    def test_try_parse_block_missing_rbrace(self):
        tokens = [
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.BREAK, "break"),
            self._create_token(TokenType.SEMICOLON, ";"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_block", "Expected '}' at the end of block.")

    # =========================================================================
    # TESTS FOR: _try_parse_statement
    # =========================================================================

    def test_try_parse_statement_returns_none(self):
        tokens = [self._create_token(TokenType.RBRACE, "}"), self._create_token(TokenType.EOF)]
        self._assert_returns_none(tokens, "_try_parse_statement", TokenType.RBRACE)

    def test_try_parse_statement_routes_to_block(self):
        tokens = [
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_statement()
        self.assertIsInstance(result, Block)

    def test_try_parse_statement_routes_to_if(self):
        tokens = [
            self._create_token(TokenType.IF, "if"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.IDENTIFIER, "a"),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_statement()
        self.assertIsInstance(result, IfStatement)

    def test_try_parse_statement_routes_to_while(self):
        tokens = [
            self._create_token(TokenType.WHILE, "while"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.IDENTIFIER, "a"),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_statement()
        self.assertIsInstance(result, WhileStatement)

    def test_try_parse_statement_routes_to_foreach(self):
        tokens = [
            self._create_token(TokenType.FOREACH, "foreach"),
            self._create_token(TokenType.IDENTIFIER, "item"),
            self._create_token(TokenType.IN, "in"),
            self._create_token(TokenType.IDENTIFIER, "items"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_statement()
        self.assertIsInstance(result, ForeachStatement)

    def test_try_parse_statement_routes_to_try_catch(self):
        tokens = [
            self._create_token(TokenType.TRY, "try"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.CATCH, "catch"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.IDENTIFIER, "e"),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_statement()
        self.assertIsInstance(result, TryCatchStatement)

    def test_try_parse_statement_routes_to_return(self):
        tokens = [
            self._create_token(TokenType.RETURN, "return"),
            self._create_token(TokenType.SEMICOLON, ";"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_statement()
        self.assertIsInstance(result, ReturnStatement)

    def test_try_parse_statement_routes_to_break(self):
        tokens = [
            self._create_token(TokenType.BREAK, "break"),
            self._create_token(TokenType.SEMICOLON, ";"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_statement()
        self.assertIsInstance(result, BreakStatement)

    def test_try_parse_statement_routes_to_continue(self):
        tokens = [
            self._create_token(TokenType.CONTINUE, "continue"),
            self._create_token(TokenType.SEMICOLON, ";"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_statement()
        self.assertIsInstance(result, ContinueStatement)

    def test_try_parse_statement_routes_to_assignment_statement(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "my_func"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.SEMICOLON, ";"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_statement()
        self.assertIsInstance(result, ExpressionStatement)

    # =========================================================================
    # TESTS FOR: _try_parse_if_stmt
    # =========================================================================

    def test_try_parse_if_stmt_returns_none(self):
        tokens = [self._create_token(TokenType.WHILE, "while"), self._create_token(TokenType.EOF)]
        self._assert_returns_none(tokens, "_try_parse_if_stmt", TokenType.WHILE)

    def test_try_parse_if_stmt_simple(self):
        tokens = [
            self._create_token(TokenType.IF, "if"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.IDENTIFIER, "condition"),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_if_stmt()
        
        self.assertIsInstance(result, IfStatement)
        self.assertIsInstance(result.condition, IdentifierExpression)
        self.assertIsInstance(result.body, Block)
        self.assertEqual(len(result.elif_blocks), 0)
        self.assertIsNone(result.else_body)

    def test_try_parse_if_stmt_with_else(self):
        tokens = [
            self._create_token(TokenType.IF, "if"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.IDENTIFIER, "a"),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.ELSE, "else"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_if_stmt()
        
        self.assertIsInstance(result, IfStatement)
        self.assertEqual(len(result.elif_blocks), 0)
        self.assertIsInstance(result.else_body, Block)

    def test_try_parse_if_stmt_full_chain(self):
        tokens = [
            self._create_token(TokenType.IF, "if"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.IDENTIFIER, "a"),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            
            self._create_token(TokenType.ELIF, "elif"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.IDENTIFIER, "b"),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            
            self._create_token(TokenType.ELIF, "elif"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.IDENTIFIER, "c"),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            
            self._create_token(TokenType.ELSE, "else"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_if_stmt()
        
        self.assertIsInstance(result, IfStatement)
        self.assertEqual(len(result.elif_blocks), 2)
        self.assertEqual(result.elif_blocks[0].condition.name, "b")
        self.assertEqual(result.elif_blocks[1].condition.name, "c")
        self.assertIsInstance(result.else_body, Block)

    def test_try_parse_if_stmt_missing_if_block(self):
        tokens = [
            self._create_token(TokenType.IF, "if"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.IDENTIFIER, "a"),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_if_stmt", "Expected block '{ ... }' after 'if' condition.")

    def test_try_parse_if_stmt_missing_elif_block(self):
        tokens = [
            self._create_token(TokenType.IF, "if"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.IDENTIFIER, "a"),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.ELIF, "elif"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.IDENTIFIER, "b"),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_if_stmt", "Expected block '{ ... }' after 'elif' condition.")

    def test_try_parse_if_stmt_missing_else_block(self):
        tokens = [
            self._create_token(TokenType.IF, "if"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.IDENTIFIER, "a"),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.ELSE, "else"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_if_stmt", "Expected block '{ ... }' after 'else'.")

    def test_try_parse_if_stmt_missing_lparen(self):
        tokens = [
            self._create_token(TokenType.IF, "if"),
            self._create_token(TokenType.IDENTIFIER, "a"),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_if_stmt", "Expected '(' before 'if' condition.")

    def test_try_parse_if_stmt_missing_condition(self):
        tokens = [
            self._create_token(TokenType.IF, "if"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_if_stmt", "Expected expression for 'if' condition.")

    def test_try_parse_if_stmt_missing_rparen(self):
        tokens = [
            self._create_token(TokenType.IF, "if"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.IDENTIFIER, "a"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_if_stmt", "Expected ')' after 'if' condition.")

    def test_try_parse_if_stmt_elif_missing_lparen(self):
        tokens = [
            self._create_token(TokenType.IF, "if"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.IDENTIFIER, "a"),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            
            self._create_token(TokenType.ELIF, "elif"),
            self._create_token(TokenType.IDENTIFIER, "b"),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_if_stmt", "Expected '(' before 'elif' condition.")

    def test_try_parse_if_stmt_elif_missing_condition(self):
        tokens = [
            self._create_token(TokenType.IF, "if"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.IDENTIFIER, "a"),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            
            self._create_token(TokenType.ELIF, "elif"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_if_stmt", "Expected expression for 'elif' condition.")

    def test_try_parse_if_stmt_elif_missing_rparen(self):
        tokens = [
            self._create_token(TokenType.IF, "if"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.IDENTIFIER, "a"),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            
            self._create_token(TokenType.ELIF, "elif"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.IDENTIFIER, "b"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_if_stmt", "Expected ')' after 'elif' condition.")

    # =========================================================================
    # TESTS FOR: _try_parse_while_stmt
    # =========================================================================

    def test_try_parse_while_stmt_returns_none(self):
        tokens = [self._create_token(TokenType.IF, "if"), self._create_token(TokenType.EOF)]
        self._assert_returns_none(tokens, "_try_parse_while_stmt", TokenType.IF)

    def test_try_parse_while_stmt_valid(self):
        tokens = [
            self._create_token(TokenType.WHILE, "while"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.IDENTIFIER, "condition"),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_while_stmt()
        
        self.assertIsInstance(result, WhileStatement)
        self.assertIsInstance(result.condition, IdentifierExpression)
        self.assertIsInstance(result.body, Block)

    def test_try_parse_while_stmt_missing_lparen(self):
        tokens = [
            self._create_token(TokenType.WHILE, "while"),
            self._create_token(TokenType.IDENTIFIER, "condition"),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_while_stmt", "Expected '(' before 'while' condition.")

    def test_try_parse_while_stmt_missing_condition(self):
        tokens = [
            self._create_token(TokenType.WHILE, "while"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_while_stmt", "Expected expression for 'while' condition.")

    def test_try_parse_while_stmt_missing_rparen(self):
        tokens = [
            self._create_token(TokenType.WHILE, "while"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.IDENTIFIER, "condition"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_while_stmt", "Expected ')' after 'while' condition.")

    def test_try_parse_while_stmt_missing_block(self):
        tokens = [
            self._create_token(TokenType.WHILE, "while"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.IDENTIFIER, "condition"),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_while_stmt", "Expected block '{ ... }' after 'while' condition.")

    # =========================================================================
    # TESTS FOR: _try_parse_foreach_stmt
    # =========================================================================

    def test_try_parse_foreach_stmt_returns_none(self):
        tokens = [self._create_token(TokenType.WHILE, "while"), self._create_token(TokenType.EOF)]
        self._assert_returns_none(tokens, "_try_parse_foreach_stmt", TokenType.WHILE)

    def test_try_parse_foreach_stmt_valid(self):
        tokens = [
            self._create_token(TokenType.FOREACH, "foreach"),
            self._create_token(TokenType.IDENTIFIER, "item"),
            self._create_token(TokenType.IN, "in"),
            self._create_token(TokenType.IDENTIFIER, "items"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_foreach_stmt()
        
        self.assertIsInstance(result, ForeachStatement)
        self.assertEqual(result.iterator_name, "item")
        self.assertIsInstance(result.collection, IdentifierExpression)
        self.assertEqual(result.collection.name, "items")
        self.assertIsInstance(result.body, Block)

    def test_try_parse_foreach_stmt_missing_iterator_name(self):
        tokens = [
            self._create_token(TokenType.FOREACH, "foreach"),
            self._create_token(TokenType.IN, "in"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_foreach_stmt", "Expected iterator variable name after 'foreach'.")

    def test_try_parse_foreach_stmt_missing_in_keyword(self):
        tokens = [
            self._create_token(TokenType.FOREACH, "foreach"),
            self._create_token(TokenType.IDENTIFIER, "item"),
            self._create_token(TokenType.IDENTIFIER, "items"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_foreach_stmt", "Expected 'in' after iterator name 'item'.")

    def test_try_parse_foreach_stmt_missing_collection(self):
        tokens = [
            self._create_token(TokenType.FOREACH, "foreach"),
            self._create_token(TokenType.IDENTIFIER, "item"),
            self._create_token(TokenType.IN, "in"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_foreach_stmt", "Expected expression for collection after 'in'.")

    def test_try_parse_foreach_stmt_missing_block(self):
        tokens = [
            self._create_token(TokenType.FOREACH, "foreach"),
            self._create_token(TokenType.IDENTIFIER, "item"),
            self._create_token(TokenType.IN, "in"),
            self._create_token(TokenType.IDENTIFIER, "items"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_foreach_stmt", "Expected block '{ ... }' for 'foreach' loop body.")

    # =========================================================================
    # TESTS FOR: _try_parse_try_catch_stmt
    # =========================================================================

    def test_try_parse_try_catch_stmt_returns_none(self):
        tokens = [self._create_token(TokenType.IF, "if"), self._create_token(TokenType.EOF)]
        self._assert_returns_none(tokens, "_try_parse_try_catch_stmt", TokenType.IF)

    def test_try_parse_try_catch_stmt_single_catch(self):
        tokens = [
            self._create_token(TokenType.TRY, "try"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.CATCH, "catch"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.IDENTIFIER, "e"),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_try_catch_stmt()
        
        self.assertIsInstance(result, TryCatchStatement)
        self.assertIsInstance(result.try_block, Block)
        self.assertEqual(len(result.catch_blocks), 1)
        self.assertEqual(result.catch_blocks[0].error_name, "e")

    def test_try_parse_try_catch_stmt_multiple_catches(self):
        tokens = [
            self._create_token(TokenType.TRY, "try"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.CATCH, "catch"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.IDENTIFIER, "err1"),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.CATCH, "catch"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.IDENTIFIER, "err2"),
            self._create_token(TokenType.EQ, "=="),
            self._create_token(TokenType.IDENTIFIER, "NetworkError"),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_try_catch_stmt()
        
        self.assertIsInstance(result, TryCatchStatement)
        self.assertEqual(len(result.catch_blocks), 2)
        self.assertEqual(result.catch_blocks[0].error_name, "err1")
        self.assertEqual(result.catch_blocks[1].error_name, "err2")
        self.assertEqual(result.catch_blocks[1].error_alias, "NetworkError")

    def test_try_parse_try_catch_stmt_missing_try_block(self):
        tokens = [
            self._create_token(TokenType.TRY, "try"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_try_catch_stmt", "Expected block '{ ... }' after 'try' keyword.")

    def test_try_parse_try_catch_stmt_missing_catch_block(self):
        tokens = [
            self._create_token(TokenType.TRY, "try"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_try_catch_stmt", "Expected at least one 'catch' block after 'try' block.")

    # =========================================================================
    # TESTS FOR: _try_parse_catch_block
    # =========================================================================

    def test_try_parse_catch_block_returns_none(self):
        tokens = [self._create_token(TokenType.TRY, "try"), self._create_token(TokenType.EOF)]
        self._assert_returns_none(tokens, "_try_parse_catch_block", TokenType.TRY)

    def test_try_parse_catch_block_simple(self):
        # catch (e) { }
        tokens = [
            self._create_token(TokenType.CATCH, "catch"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.IDENTIFIER, "e"),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_catch_block()
        
        self.assertIsInstance(result, CatchBlock)
        self.assertEqual(result.error_name, "e")
        self.assertIsNone(result.error_alias)
        self.assertIsInstance(result.body, Block)

    def test_try_parse_catch_block_with_alias(self):
        # catch (err == ValueError) { }
        tokens = [
            self._create_token(TokenType.CATCH, "catch"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.IDENTIFIER, "err"),
            self._create_token(TokenType.EQ, "=="),
            self._create_token(TokenType.IDENTIFIER, "ValueError"),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.RBRACE, "}"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_catch_block()
        
        self.assertIsInstance(result, CatchBlock)
        self.assertEqual(result.error_name, "err")
        self.assertEqual(result.error_alias, "ValueError")
        self.assertIsInstance(result.body, Block)

    def test_try_parse_catch_block_missing_lparen(self):
        tokens = [
            self._create_token(TokenType.CATCH, "catch"),
            self._create_token(TokenType.IDENTIFIER, "e"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_catch_block", "Expected '(' after 'catch'.")

    def test_try_parse_catch_block_missing_identifier(self):
        tokens = [
            self._create_token(TokenType.CATCH, "catch"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_catch_block", "Expected error variable name")

    def test_try_parse_catch_block_missing_alias_after_eq(self):
        tokens = [
            self._create_token(TokenType.CATCH, "catch"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.IDENTIFIER, "e"),
            self._create_token(TokenType.EQ, "=="),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_catch_block", "Expected error type identifier after '=='.")

    def test_try_parse_catch_block_missing_rparen(self):
        tokens = [
            self._create_token(TokenType.CATCH, "catch"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.IDENTIFIER, "e"),
            self._create_token(TokenType.LBRACE, "{"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_catch_block", "Expected ')' after 'catch' condition.")

    def test_try_parse_catch_block_missing_block(self):
        tokens = [
            self._create_token(TokenType.CATCH, "catch"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.IDENTIFIER, "e"),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_catch_block", "Expected block '{ ... }' after 'catch' condition.")

    # =========================================================================
    # TESTS FOR: _try_parse_return_stmt
    # =========================================================================

    def test_try_parse_return_stmt_returns_none(self):
        tokens = [self._create_token(TokenType.INT_LITERAL, 42), self._create_token(TokenType.EOF)]
        self._assert_returns_none(tokens, "_try_parse_return_stmt", TokenType.INT_LITERAL)

    def test_try_parse_return_stmt_with_expression(self):
        tokens = [
            self._create_token(TokenType.RETURN, "return"),
            self._create_token(TokenType.STRING_LITERAL, "string"),
            self._create_token(TokenType.SEMICOLON, ";"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_return_stmt()
        
        self.assertIsInstance(result, ReturnStatement)
        self.assertIsInstance(result.expression, StringLiteralExpression)
        self.assertEqual(result.expression.value, "string")

    def test_try_parse_return_stmt_without_expression(self):
        tokens = [
            self._create_token(TokenType.RETURN, "return"),
            self._create_token(TokenType.SEMICOLON, ";"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_return_stmt()
        
        self.assertIsInstance(result, ReturnStatement)
        self.assertIsNone(result.expression)

    def test_try_parse_return_stmt_missing_semicolon(self):
        tokens = [
            self._create_token(TokenType.RETURN, "return"),
            self._create_token(TokenType.INT_LITERAL, 1),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_return_stmt", "Expected ';' after return statement.")

    # =========================================================================
    # TESTS FOR: _try_parse_break_stmt
    # =========================================================================

    def test_try_parse_break_stmt_returns_none(self):
        tokens = [self._create_token(TokenType.CONTINUE, "continue"), self._create_token(TokenType.EOF)]
        self._assert_returns_none(tokens, "_try_parse_break_stmt", TokenType.CONTINUE)

    def test_try_parse_break_stmt_valid(self):
        tokens = [
            self._create_token(TokenType.BREAK, "break"),
            self._create_token(TokenType.SEMICOLON, ";"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_break_stmt()
        
        self.assertIsInstance(result, BreakStatement)

    def test_try_parse_break_stmt_missing_semicolon(self):
        tokens = [
            self._create_token(TokenType.BREAK, "break"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_break_stmt", "Expected ';' after 'break' statement.")

    # =========================================================================
    # TESTS FOR: _try_parse_continue_stmt
    # =========================================================================

    def test_try_parse_continue_stmt_returns_none(self):
        tokens = [self._create_token(TokenType.BREAK, "break"), self._create_token(TokenType.EOF)]
        self._assert_returns_none(tokens, "_try_parse_continue_stmt", TokenType.BREAK)

    def test_try_parse_continue_stmt_valid(self):
        tokens = [
            self._create_token(TokenType.CONTINUE, "continue"),
            self._create_token(TokenType.SEMICOLON, ";"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_continue_stmt()
        
        self.assertIsInstance(result, ContinueStatement)

    def test_try_parse_continue_stmt_missing_semicolon(self):
        tokens = [
            self._create_token(TokenType.CONTINUE, "continue"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_continue_stmt", "Expected ';' after 'continue' statement.")

    # =========================================================================
    # TESTS FOR: _try_parse_assignment_statement
    # =========================================================================

    def test_try_parse_assignment_statement_returns_none(self):
        tokens = [self._create_token(TokenType.RBRACE, "}"), self._create_token(TokenType.EOF)]
        self._assert_returns_none(tokens, "_try_parse_assignment_statement", TokenType.RBRACE)

    def test_try_parse_assignment_statement_valid(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "x"),
            self._create_token(TokenType.ASSIGN, "="),
            self._create_token(TokenType.INT_LITERAL, 10),
            self._create_token(TokenType.SEMICOLON, ";"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_assignment_statement()
        
        self.assertIsInstance(result, ExpressionStatement)
        self.assertIsInstance(result.expression, AssignmentExpression)
        self.assertEqual(result.expression.left.name, "x")
        self.assertEqual(parser._current_token.type, TokenType.EOF)

    def test_try_parse_assignment_statement_missing_semicolon(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "call"),
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_assignment_statement", "Expected ';' at the end of statement.")

    def test_try_parse_assignment_statement_rejects_invalid_chaining(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "a"),
            self._create_token(TokenType.ASSIGN, "="),
            self._create_token(TokenType.IDENTIFIER, "b"),
            self._create_token(TokenType.ASSIGN, "="),
            self._create_token(TokenType.IDENTIFIER, "c"),
            self._create_token(TokenType.SEMICOLON, ";"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_assignment_statement", "Expected ';' at the end of statement.")

    # =========================================================================
    # TESTS FOR: _try_parse_logic_or
    # =========================================================================

    def test_try_parse_logic_or_returns_none(self):
        tokens = [self._create_token(TokenType.SEMICOLON, ";"), self._create_token(TokenType.EOF)]
        self._assert_returns_none(tokens, "_try_parse_logic_or", TokenType.SEMICOLON)

    def test_try_parse_logic_or_valid(self):
        tokens = [
            self._create_token(TokenType.FALSE, False),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_logic_or()
        
        self.assertIsInstance(result, BoolLiteralExpression)
        self.assertEqual(result.value, False)

    def test_try_parse_logic_or_chained(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "a"),
            self._create_token(TokenType.OR, "or"),
            self._create_token(TokenType.IDENTIFIER, "b"),
            self._create_token(TokenType.OR, "or"),
            self._create_token(TokenType.IDENTIFIER, "c"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_logic_or()
        
        self.assertIsInstance(result, OrExpression)
        self.assertEqual(result.right.name, "c")
        self.assertIsInstance(result.left, OrExpression)
        self.assertEqual(result.left.left.name, "a")
        self.assertEqual(result.left.right.name, "b")

    def test_try_parse_logic_or_missing_right(self):
        tokens = [
            self._create_token(TokenType.FALSE, False),
            self._create_token(TokenType.OR, "or"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_logic_or", "Expected expression after 'or'.")

    # =========================================================================
    # TESTS FOR: _try_parse_logic_and
    # =========================================================================

    def test_try_parse_logic_and_returns_none(self):
        tokens = [self._create_token(TokenType.SEMICOLON, ";"), self._create_token(TokenType.EOF)]
        self._assert_returns_none(tokens, "_try_parse_logic_and", TokenType.SEMICOLON)

    def test_try_parse_logic_and_chained(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "a"),
            self._create_token(TokenType.AND, "and"),
            self._create_token(TokenType.IDENTIFIER, "b"),
            self._create_token(TokenType.AND, "and"),
            self._create_token(TokenType.IDENTIFIER, "c"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_logic_and()
        
        self.assertIsInstance(result, AndExpression)
        self.assertEqual(result.right.name, "c")
        self.assertIsInstance(result.left, AndExpression)
        self.assertEqual(result.left.left.name, "a")
        self.assertEqual(result.left.right.name, "b")

    def test_try_parse_logic_and_missing_right(self):
        tokens = [
            self._create_token(TokenType.TRUE, True),
            self._create_token(TokenType.AND, "and"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_logic_and", "Expected expression after 'and'.")

    # =========================================================================
    # TESTS FOR: _try_parse_equality
    # =========================================================================

    def test_try_parse_equality_returns_none(self):
        tokens = [self._create_token(TokenType.SEMICOLON, ";"), self._create_token(TokenType.EOF)]
        self._assert_returns_none(tokens, "_try_parse_equality", TokenType.SEMICOLON)

    def test_try_parse_equality_no_operator(self):
        tokens = [self._create_token(TokenType.INT_LITERAL, 100), self._create_token(TokenType.EOF)]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_equality()
        self.assertIsInstance(result, IntLiteralExpression)

    def test_try_parse_equality_eq_and_neq(self):
        tokens_eq = [
            self._create_token(TokenType.IDENTIFIER, "a"),
            self._create_token(TokenType.EQ, "=="),
            self._create_token(TokenType.IDENTIFIER, "b"),
            self._create_token(TokenType.EOF)
        ]
        parser_eq, _ = self._create_parser(tokens_eq)
        result_eq = parser_eq._try_parse_equality()
        
        self.assertIsInstance(result_eq, EqualsExpression)
        self.assertEqual(result_eq.left.name, "a")
        self.assertEqual(result_eq.right.name, "b")

        tokens_neq = [
            self._create_token(TokenType.IDENTIFIER, "a"),
            self._create_token(TokenType.NEQ, "!="),
            self._create_token(TokenType.IDENTIFIER, "b"),
            self._create_token(TokenType.EOF)
        ]
        parser_neq, _ = self._create_parser(tokens_neq)
        result_neq = parser_neq._try_parse_equality()
        
        self.assertIsInstance(result_neq, NotEqualsExpression)

    def test_try_parse_equality_missing_right_operand(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "a"),
            self._create_token(TokenType.EQ, "=="),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_equality", "Expected expression after '=='.")

    def test_try_parse_equality_does_not_chain(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "a"),
            self._create_token(TokenType.EQ, "=="),
            self._create_token(TokenType.IDENTIFIER, "b"),
            self._create_token(TokenType.EQ, "=="),
            self._create_token(TokenType.IDENTIFIER, "c"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_equality()
        
        self.assertIsInstance(result, EqualsExpression)
        self.assertEqual(result.left.name, "a")
        self.assertIsInstance(result.right, IdentifierExpression)
        self.assertEqual(result.right.name, "b")
        self.assertEqual(parser._current_token.type, TokenType.EQ)

    # =========================================================================
    # TESTS FOR: _try_parse_relational
    # =========================================================================

    def test_try_parse_relational_returns_none(self):
        tokens = [self._create_token(TokenType.IF, "if"), self._create_token(TokenType.EOF)]
        self._assert_returns_none(tokens, "_try_parse_relational", TokenType.IF)

    def test_try_parse_relational_no_operator(self):
        tokens = [self._create_token(TokenType.FLOAT_LITERAL, 4.12), self._create_token(TokenType.EOF)]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_relational()
        
        self.assertIsInstance(result, FloatLiteralExpression)
        self.assertEqual(result.value, 4.12)

    def test_try_parse_relational_is_operator(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "a"),
            self._create_token(TokenType.IS, "is"),
            self._create_token(TokenType.IDENTIFIER, "int"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_relational()
        
        self.assertIsInstance(result, IsExpression)
        self.assertIsInstance(result.left, IdentifierExpression)
        self.assertEqual(result.left.name, "a")

        self.assertIsInstance(result.right, BuiltInTypeNode)
        self.assertEqual(result.right.type, BuiltInType.INT)

    def test_try_parse_relational_is_missing_type(self):
        tokens = [
            self._create_token(TokenType.IDENTIFIER, "a"),
            self._create_token(TokenType.IS, "is"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_relational", "Expected identifier (type name) after 'is' operator.")

    def test_try_parse_relational_standard_operators(self):
        tokens_less = [
            self._create_token(TokenType.INT_LITERAL, 5),
            self._create_token(TokenType.LESS, "<"),
            self._create_token(TokenType.INT_LITERAL, 10),
            self._create_token(TokenType.EOF)
        ]
        parser_less, _ = self._create_parser(tokens_less)
        result_less = parser_less._try_parse_relational()
        
        self.assertIsInstance(result_less, LessThanExpression)
        self.assertEqual(result_less.left.value, 5)
        self.assertEqual(result_less.right.value, 10)

        tokens_greater_eq = [
            self._create_token(TokenType.INT_LITERAL, 20),
            self._create_token(TokenType.GREATER_EQ, ">="),
            self._create_token(TokenType.INT_LITERAL, 20),
            self._create_token(TokenType.EOF)
        ]
        parser_greater_eq, _ = self._create_parser(tokens_greater_eq)
        result_greater_eq = parser_greater_eq._try_parse_relational()
        
        self.assertIsInstance(result_greater_eq, GreaterThanOrEqualExpression)
        self.assertEqual(result_greater_eq.left.value, 20)
        self.assertEqual(result_greater_eq.right.value, 20)

    def test_try_parse_relational_missing_right_operand(self):
        tokens = [
            self._create_token(TokenType.INT_LITERAL, 5),
            self._create_token(TokenType.LESS, "<"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_relational", "Expected expression after '<'.")

    # =========================================================================
    # TESTS FOR: _try_parse_additive
    # =========================================================================

    def test_try_parse_additive_returns_none(self):
        tokens = [self._create_token(TokenType.SEMICOLON, ";"), self._create_token(TokenType.EOF)]
        self._assert_returns_none(tokens, "_try_parse_additive", TokenType.SEMICOLON)

    def test_try_parse_additive_single_value(self):
        tokens = [self._create_token(TokenType.INT_LITERAL, 10), self._create_token(TokenType.EOF)]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_additive()
        
        self.assertIsInstance(result, IntLiteralExpression)
        self.assertEqual(result.value, 10)

    def test_try_parse_additive_simple(self):
        tokens = [
            self._create_token(TokenType.INT_LITERAL, 5),
            self._create_token(TokenType.PLUS, "+"),
            self._create_token(TokenType.INT_LITERAL, 7),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_additive()
        
        self.assertIsInstance(result, AdditionExpression)
        self.assertEqual(result.left.value, 5)
        self.assertEqual(result.right.value, 7)

    def test_try_parse_additive_chained_left_associativity(self):
        tokens = [
            self._create_token(TokenType.INT_LITERAL, 10),
            self._create_token(TokenType.MINUS, "-"),
            self._create_token(TokenType.INT_LITERAL, 5),
            self._create_token(TokenType.MINUS, "-"),
            self._create_token(TokenType.INT_LITERAL, 2),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_additive()
        
        self.assertIsInstance(result, SubtractionExpression)
        self.assertEqual(result.right.value, 2)
        self.assertIsInstance(result.left, SubtractionExpression)
        self.assertEqual(result.left.left.value, 10)
        self.assertEqual(result.left.right.value, 5)

    def test_try_parse_additive_missing_right_operand(self):
        tokens = [
            self._create_token(TokenType.INT_LITERAL, 5),
            self._create_token(TokenType.PLUS, "+"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_additive", "Expected expression")

    # =========================================================================
    # TESTS FOR: _try_parse_multiplicative
    # =========================================================================

    def test_try_parse_multiplicative_returns_none(self):
        tokens = [self._create_token(TokenType.ENUM, "enum"), self._create_token(TokenType.EOF)]
        self._assert_returns_none(tokens, "_try_parse_multiplicative", TokenType.ENUM)

    def test_try_parse_multiplicative_single_value(self):
        tokens = [self._create_token(TokenType.INT_LITERAL, 42), self._create_token(TokenType.EOF)]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_multiplicative()
        
        self.assertIsInstance(result, IntLiteralExpression)
        self.assertEqual(result.value, 42)

    def test_try_parse_multiplicative_simple(self):
        tokens = [
            self._create_token(TokenType.INT_LITERAL, 2),
            self._create_token(TokenType.MUL, "*"),
            self._create_token(TokenType.INT_LITERAL, 3),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_multiplicative()
        
        self.assertIsInstance(result, MultiplicationExpression)
        self.assertEqual(result.left.value, 2)
        self.assertEqual(result.right.value, 3)

    def test_try_parse_multiplicative_chained_left_associativity(self):
        tokens = [
            self._create_token(TokenType.INT_LITERAL, 12),
            self._create_token(TokenType.DIV, "/"),
            self._create_token(TokenType.INT_LITERAL, 2),
            self._create_token(TokenType.MUL, "*"),
            self._create_token(TokenType.INT_LITERAL, 3),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_multiplicative()
        
        self.assertIsInstance(result, MultiplicationExpression)
        self.assertEqual(result.right.value, 3)
        self.assertIsInstance(result.left, DivisionExpression)
        self.assertEqual(result.left.left.value, 12)
        self.assertEqual(result.left.right.value, 2)

    def test_try_parse_multiplicative_missing_right_operand(self):
        tokens = [
            self._create_token(TokenType.INT_LITERAL, 5),
            self._create_token(TokenType.MUL, "*"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_multiplicative", "Expected expression")

    # =========================================================================
    # TESTS FOR: _try_parse_unary
    # =========================================================================

    def test_try_parse_unary_returns_none(self):
        tokens = [self._create_token(TokenType.PLUS, "+"), self._create_token(TokenType.EOF)]
        self._assert_returns_none(tokens, "_try_parse_unary", TokenType.PLUS)
        
    def test_try_parse_unary_no_operator(self):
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

    def test_try_parse_unary_multiple_operators_raises_error(self):
        tokens = [
            self._create_token(TokenType.NOT, "!"),
            self._create_token(TokenType.NOT, "!"),
            self._create_token(TokenType.TRUE, True),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_unary", "Expected expression after '!'.")

    def test_try_parse_unary_mixed_operators_raises_error(self):
        tokens = [
            self._create_token(TokenType.NOT, "!"),
            self._create_token(TokenType.MINUS, "-"),
            self._create_token(TokenType.INT_LITERAL, 997),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_unary", "Expected expression after '!'.")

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
            self._create_token(TokenType.IDENTIFIER, "float"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_cast()
        
        self.assertIsInstance(result, CastExpression)
        self.assertEqual(result.operand.value, 918)
        self.assertIsInstance(result.target_type, BuiltInTypeNode)
        self.assertEqual(result.target_type.type, BuiltInType.FLOAT)

    def test_try_parse_cast_multiple(self):
        tokens = [
            self._create_token(TokenType.STRING_LITERAL, "500.2"),
            self._create_token(TokenType.AS, "as"),
            self._create_token(TokenType.IDENTIFIER, "float"),
            self._create_token(TokenType.AS, "as"),
            self._create_token(TokenType.IDENTIFIER, "int"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_cast()
        
        self.assertIsInstance(result, CastExpression)
        self.assertIsInstance(result.target_type, BuiltInTypeNode)
        self.assertEqual(result.target_type.type, BuiltInType.INT)
        self.assertIsInstance(result.operand, CastExpression)
        self.assertIsInstance(result.operand.target_type, BuiltInTypeNode)
        self.assertEqual(result.operand.target_type.type, BuiltInType.FLOAT)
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

        parser_call, _ = self._create_parser([
            self._create_token(TokenType.IDENTIFIER, "Error"), 
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.EOF)
        ])
        self.assertIsInstance(parser_call._try_parse_base_expr(), FunctionCallExpression)

        parser_id, _ = self._create_parser([self._create_token(TokenType.IDENTIFIER, "my_var"), self._create_token(TokenType.EOF)])
        self.assertIsInstance(parser_id._try_parse_base_expr(), IdentifierExpression)

    def test_try_parse_base_expr_returns_none(self):
        tokens = [self._create_token(TokenType.PLUS, "+"), self._create_token(TokenType.EOF)]
        self._assert_returns_none(tokens, "_try_parse_base_expr", TokenType.PLUS)

    # =========================================================================
    # TESTS FOR: _try_parse_parenthesized_logic_or
    # =========================================================================

    def test_try_parse_parenthesized_logic_or_returns_none(self):
        tokens = [self._create_token(TokenType.INT_LITERAL, 444), self._create_token(TokenType.EOF)]
        self._assert_returns_none(tokens, "_try_parse_parenthesized_logic_or", TokenType.INT_LITERAL)

    def test_try_parse_parenthesized_logic_or_valid(self):
        tokens = [
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.INT_LITERAL, 612),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.EOF)
        ]
        parser, _ = self._create_parser(tokens)
        result = parser._try_parse_parenthesized_logic_or()
        
        self.assertIsInstance(result, IntLiteralExpression)
        self.assertEqual(result.value, 612)

    def test_try_parse_parenthesized_logic_or_missing_rparen(self):
        tokens = [
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.INT_LITERAL, 20),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_parenthesized_logic_or", "Expected ')' after expression.")

    def test_try_parse_parenthesized_logic_or_empty(self):
        tokens = [
            self._create_token(TokenType.LPAREN, "("),
            self._create_token(TokenType.RPAREN, ")"),
            self._create_token(TokenType.EOF)
        ]
        self._assert_syntax_error(tokens, "_try_parse_parenthesized_logic_or", "Expected expression inside parentheses.")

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
        
        self.assertEqual(result.function_name, "my_func")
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