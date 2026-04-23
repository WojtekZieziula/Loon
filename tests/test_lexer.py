import unittest
from tokens import TokenType
from lexer import Lexer
from stream_reader import StreamReader


class TestLexer(unittest.TestCase):
    def assert_next_token(self, lexer: Lexer, expected_type: TokenType, expected_value=None):
        token = lexer.get_next_token()
        
        self.assertEqual(
            token.type, expected_type, 
            f"Expected type {expected_type}, but got {token.type} for value '{token.value}'"
        )
        
        if expected_value is not None:
            self.assertEqual(
                token.value, expected_value, 
                f"Expected value '{expected_value}', but got '{token.value}'"
            )

    def assert_next_token_with_pos(self, lexer: Lexer, expected_type: TokenType, expected_value, 
                                   expected_line: int, expected_col: int, expected_offset: int):
        """Helper method to fetch the next token and assert its full state (type, value, and position)."""
        token = lexer.get_next_token()

        self.assertEqual(
            token.type, expected_type, 
            f"Expected type {expected_type}, got {token.type}. Token value: {repr(token.value)}"
        )
        self.assertEqual(
            token.value, expected_value, 
            f"Expected value {repr(expected_value)}, got {repr(token.value)}"
        )
        self.assertEqual(
            token.line, expected_line, 
            f"Expected line {expected_line}, got {token.line} for token {repr(token.value)}"
        )
        self.assertEqual(
            token.column, expected_col, 
            f"Expected column {expected_col}, got {token.column} for token {repr(token.value)}"
        )
        self.assertEqual(
            token.offset, expected_offset, 
            f"Expected offset {expected_offset}, got {token.offset} for token {repr(token.value)}"
        )

    def test_line_and_column_tracking(self):
        source_code = "var1\r\n    var2\n\nvar3"
        with StreamReader.from_string(source_code) as reader:
            lexer = Lexer(reader)

            self.assert_next_token_with_pos(lexer, TokenType.IDENTIFIER, "var1", 1, 1, 0)
            self.assert_next_token_with_pos(lexer, TokenType.IDENTIFIER, "var2", 2, 5, 10)
            self.assert_next_token_with_pos(lexer, TokenType.IDENTIFIER, "var3", 4, 1, 16)
            self.assert_next_token_with_pos(lexer, TokenType.EOF, "", 4, 5, 20)

    def test_whitespace_skip(self):
        # Whitespace only
        with StreamReader.from_string("   \n \t \t \r \n  ") as reader:
            lexer = Lexer(reader)
            self.assert_next_token_with_pos(lexer, TokenType.EOF, "", 4, 3, 14)

        # Trailing whitespace
        with StreamReader.from_string("var2   \t \n \n") as reader:
            lexer = Lexer(reader)
            self.assert_next_token_with_pos(lexer, TokenType.IDENTIFIER, "var2", 1, 1, 0)
            self.assert_next_token_with_pos(lexer, TokenType.EOF, "", 3, 1, 12)

        messy_code = "a \n \t  # some comment\n\n  # \n \t b"
        with StreamReader.from_string(messy_code) as reader:
            lexer = Lexer(reader)
            self.assert_next_token_with_pos(lexer, TokenType.IDENTIFIER, "a", 1, 1, 0)
            self.assert_next_token_with_pos(lexer, TokenType.COMMENT, " some comment", 2, 5, 7)
            self.assert_next_token_with_pos(lexer, TokenType.COMMENT, " ", 4, 3, 25)
            self.assert_next_token_with_pos(lexer, TokenType.IDENTIFIER, "b", 5, 4, 31)
            self.assert_next_token_with_pos(lexer, TokenType.EOF, "", 5, 5, 32)
        
    def test_comment_interrupted_by_eof(self):
        with StreamReader.from_string("var1 = 10 # end") as reader:
            lexer = Lexer(reader)
            self.assert_next_token_with_pos(lexer, TokenType.IDENTIFIER, "var1", 1, 1, 0)
            self.assert_next_token_with_pos(lexer, TokenType.ASSIGN, "=", 1, 6, 5)
            self.assert_next_token_with_pos(lexer, TokenType.INT_LITERAL, 10, 1, 8, 7)
            self.assert_next_token_with_pos(lexer, TokenType.COMMENT, " end", 1, 11, 10)
            self.assert_next_token_with_pos(lexer, TokenType.EOF, "", 1, 16, 15)

    def test_empty_and_concatenated_comments(self):
        with StreamReader.from_string("#\n##\n#\nvar3") as reader:
            lexer = Lexer(reader)
            self.assert_next_token_with_pos(lexer, TokenType.COMMENT, "", 1, 1, 0)
            self.assert_next_token_with_pos(lexer, TokenType.COMMENT, "#", 2, 1, 2)
            self.assert_next_token_with_pos(lexer, TokenType.COMMENT, "", 3, 1, 5)
            self.assert_next_token_with_pos(lexer, TokenType.IDENTIFIER, "var3", 4, 1, 7)
            self.assert_next_token_with_pos(lexer, TokenType.EOF, "", 4, 5, 11)

    def test_comment_length_limits(self):
        temp_lexer = Lexer(StreamReader.from_string(""))
        limit = temp_lexer.config.max_comment_length

        comment_content = "a" * limit
        source = "#" + comment_content

        with StreamReader.from_string(source) as reader:
            lexer = Lexer(reader)
            self.assert_next_token_with_pos(lexer, TokenType.COMMENT, comment_content, 1, 1, 0)
            self.assert_next_token_with_pos(lexer, TokenType.EOF, "", 1, limit + 2, limit + 1)

        too_long_content = comment_content + "a"
        too_long_source = "#" + too_long_content
        expected_overflow_column = limit + 2            # +2 because comment content is starting at column 2

        with StreamReader.from_string(too_long_source) as reader:
            lexer = Lexer(reader)

            expected_error_regex = rf"\[Lexical Error\] Line 1, Column {expected_overflow_column}: Comment exceeds maximum length"
            
            with self.assertRaisesRegex(ValueError, expected_error_regex):
                lexer.get_next_token()

    def test_random_comment(self):
        content = r' if \r\n "żółć" \\\ \x {} \t @ ^&()'
        source = '#' + content

        with StreamReader.from_string(source) as reader:
            lexer = Lexer(reader)
            self.assert_next_token_with_pos(lexer, TokenType.COMMENT, content, 1, 1, 0)

        content = ' if \t "żółć" { } ' 
        source = "#" + content

        with StreamReader.from_string(source) as reader:
            lexer = Lexer(reader)
            self.assert_next_token_with_pos(lexer, TokenType.COMMENT, content, 1, 1, 0)

    def test_comment_inside_quotes(self):
        with StreamReader.from_string('"text # not a comment" # real comment') as reader:
            lexer = Lexer(reader)
            self.assert_next_token_with_pos(lexer, TokenType.STRING_LITERAL, "text # not a comment", 1, 1, 0)
            self.assert_next_token_with_pos(lexer, TokenType.COMMENT, " real comment", 1, 24, 23)
            self.assert_next_token_with_pos(lexer, TokenType.EOF, "", 1, 38, 37)

    def test_dollar_sign_splits_alphanumeric_identifiers(self):
        with StreamReader.from_string("my_$variable") as reader:
            lexer = Lexer(reader)
            self.assert_next_token_with_pos(lexer, TokenType.IDENTIFIER, "my_", 1, 1, 0)
            self.assert_next_token_with_pos(lexer, TokenType.IDENTIFIER, "$", 1, 4, 3)
            self.assert_next_token_with_pos(lexer, TokenType.IDENTIFIER, "variable", 1, 5, 4)
            self.assert_next_token_with_pos(lexer, TokenType.EOF, "", 1, 13, 12)

        with StreamReader.from_string("$Variable2") as reader:
            lexer = Lexer(reader)
            self.assert_next_token_with_pos(lexer, TokenType.IDENTIFIER, "$", 1, 1, 0)
            self.assert_next_token_with_pos(lexer, TokenType.IDENTIFIER, "Variable2", 1, 2, 1)
            self.assert_next_token_with_pos(lexer, TokenType.EOF, "", 1, 11, 10)

        with StreamReader.from_string("variable$") as reader:
            lexer = Lexer(reader)
            self.assert_next_token_with_pos(lexer, TokenType.IDENTIFIER, "variable", 1, 1, 0)
            self.assert_next_token_with_pos(lexer, TokenType.IDENTIFIER, "$", 1, 9, 8)
            self.assert_next_token_with_pos(lexer, TokenType.EOF, "", 1, 10, 9)

    def test_dollar_sign_with_punctuation_and_operators(self):
        with StreamReader.from_string("($.size > 10)") as reader:
            lexer = Lexer(reader)
            self.assert_next_token_with_pos(lexer, TokenType.LPAREN, "(", 1, 1, 0)
            self.assert_next_token_with_pos(lexer, TokenType.IDENTIFIER, "$", 1, 2, 1)
            self.assert_next_token_with_pos(lexer, TokenType.DOT, ".", 1, 3, 2)
            self.assert_next_token_with_pos(lexer, TokenType.IDENTIFIER, "size", 1, 4, 3)
            self.assert_next_token_with_pos(lexer, TokenType.GREATER, ">", 1, 9, 8)
            self.assert_next_token_with_pos(lexer, TokenType.INT_LITERAL, 10, 1, 11, 10)
            self.assert_next_token_with_pos(lexer, TokenType.RPAREN, ")", 1, 13, 12)
            self.assert_next_token_with_pos(lexer, TokenType.EOF, "", 1, 14, 13)

    def test_multiple_consecutive_dollar_signs(self):
        with StreamReader.from_string("$$$") as reader:
            lexer = Lexer(reader)
            self.assert_next_token_with_pos(lexer, TokenType.IDENTIFIER, "$", 1, 1, 0)
            self.assert_next_token_with_pos(lexer, TokenType.IDENTIFIER, "$", 1, 2, 1)
            self.assert_next_token_with_pos(lexer, TokenType.IDENTIFIER, "$", 1, 3, 2)
            self.assert_next_token_with_pos(lexer, TokenType.EOF, "", 1, 4, 3)

    def test_dollar_sign_ignored_inside_strings_and_comments(self):
        code = '"cost: $100" # $ is ignored\n$'
        with StreamReader.from_string(code) as reader:
            lexer = Lexer(reader)
            self.assert_next_token_with_pos(lexer, TokenType.STRING_LITERAL, "cost: $100", 1, 1, 0)
            self.assert_next_token_with_pos(lexer, TokenType.COMMENT, " $ is ignored", 1, 14, 13)
            self.assert_next_token_with_pos(lexer, TokenType.IDENTIFIER, "$", 2, 1, 28)
            self.assert_next_token_with_pos(lexer, TokenType.EOF, "", 2, 2, 29)

    def test_basic_identifiers_and_keywords(self):
        source_code = "my_variable123 if int true false float Error Fileset Directory and or is"
        with StreamReader.from_string(source_code) as reader:
            lexer = Lexer(reader)
            self.assert_next_token(lexer, TokenType.IDENTIFIER, "my_variable123")
            self.assert_next_token(lexer, TokenType.IF, "if")
            self.assert_next_token(lexer, TokenType.INT, "int")
            self.assert_next_token(lexer, TokenType.TRUE, True)
            self.assert_next_token(lexer, TokenType.FALSE, False)
            self.assert_next_token(lexer, TokenType.FLOAT, "float")
            self.assert_next_token(lexer, TokenType.ERROR, "Error")
            self.assert_next_token(lexer, TokenType.FILESET, "Fileset")
            self.assert_next_token(lexer, TokenType.DIRECTORY, "Directory")
            self.assert_next_token(lexer, TokenType.AND, "and")
            self.assert_next_token(lexer, TokenType.OR, "or")
            self.assert_next_token(lexer, TokenType.IS, "is")

    def test_keywords_case_sensitivity_and_embedded_keywords(self):
        source_code = "IF True Int if_var true123"
        with StreamReader.from_string(source_code) as reader:
            lexer = Lexer(reader)

            self.assert_next_token(lexer, TokenType.IDENTIFIER, "IF")
            self.assert_next_token(lexer, TokenType.IDENTIFIER, "True")
            self.assert_next_token(lexer, TokenType.IDENTIFIER, "Int")
            self.assert_next_token(lexer, TokenType.IDENTIFIER, "if_var")
            self.assert_next_token(lexer, TokenType.IDENTIFIER, "true123")
            self.assert_next_token(lexer, TokenType.EOF)

    def test_identifier_length_limit(self):
        temp_lexer = Lexer(StreamReader.from_string(""))
        limit = temp_lexer.config.max_identifier_length

        valid_id = "a" * limit
        with StreamReader.from_string(valid_id) as reader:
            lexer = Lexer(reader)
            self.assert_next_token(lexer, TokenType.IDENTIFIER, valid_id)

        invalid_id = "a" * (limit + 1)
        expected_overflow_column = limit + 1
        with StreamReader.from_string(invalid_id) as reader:
            lexer = Lexer(reader)
            
            expected_error_regex = rf"\[Lexical Error\] Line 1, Column {expected_overflow_column}: Identifier exceeds maximum length"
            
            with self.assertRaisesRegex(ValueError, expected_error_regex):
                lexer.get_next_token()

    def test_invalid_identifier_starts_and_illegal_characters(self):
        # '@' is not allowed
        with StreamReader.from_string("my_var @ another_var") as reader:
            lexer = Lexer(reader)
            self.assert_next_token(lexer, TokenType.IDENTIFIER, "my_var")
            
            expected_error_regex = r"\[Lexical Error\] Line 1, Column 8: Unexpected character '@'"
            with self.assertRaisesRegex(ValueError, expected_error_regex):
                lexer.get_next_token()

        # identifier starts with '_'
        with StreamReader.from_string("_badVar") as reader:
            lexer = Lexer(reader)
            
            expected_error_regex = r"\[Lexical Error\] Line 1, Column 1: Unexpected character '_'"
            with self.assertRaisesRegex(ValueError, expected_error_regex):
                lexer.get_next_token()

        # identifier starts with a number
        with StreamReader.from_string("123badVar if") as reader:
            lexer = Lexer(reader)
            
            self.assert_next_token(lexer, TokenType.INT_LITERAL, 123)
            self.assert_next_token(lexer, TokenType.IDENTIFIER, "badVar")
            self.assert_next_token(lexer, TokenType.IF, "if")
            self.assert_next_token(lexer, TokenType.EOF, "")

        

#     def test_valid_operators(self):
#         """Tests that all valid operators defined in the language are tokenized correctly."""
#         source_code = "= == + += - -= * *= / /= < <= > >= ! !="
#         with StreamReader.from_string(source_code) as reader:
#             lexer = Lexer(reader)

#             self.assertEqual(lexer.get_next_token().type, TokenType.ASSIGN)       # =
#             self.assertEqual(lexer.get_next_token().type, TokenType.EQ)           # ==
            
#             self.assertEqual(lexer.get_next_token().type, TokenType.PLUS)         # +
#             self.assertEqual(lexer.get_next_token().type, TokenType.PLUS_ASSIGN)  # +=
            
#             self.assertEqual(lexer.get_next_token().type, TokenType.MINUS)        # -
#             self.assertEqual(lexer.get_next_token().type, TokenType.MINUS_ASSIGN) # -=

#             self.assertEqual(lexer.get_next_token().type, TokenType.MUL)          # *
#             self.assertEqual(lexer.get_next_token().type, TokenType.MUL_ASSIGN)   # *=

#             self.assertEqual(lexer.get_next_token().type, TokenType.DIV)          # /
#             self.assertEqual(lexer.get_next_token().type, TokenType.DIV_ASSIGN)   # /=
            
#             self.assertEqual(lexer.get_next_token().type, TokenType.LESS)         # <
#             self.assertEqual(lexer.get_next_token().type, TokenType.LESS_EQ)      # <=

#             self.assertEqual(lexer.get_next_token().type, TokenType.GREATER)      # >
#             self.assertEqual(lexer.get_next_token().type, TokenType.GREATER_EQ)   # >=

#             self.assertEqual(lexer.get_next_token().type, TokenType.NOT)          # !
#             self.assertEqual(lexer.get_next_token().type, TokenType.NEQ)          # !=

#             self.assertEqual(lexer.get_next_token().type, TokenType.EOF)

#     def test_invalid_operator_combinations_are_split(self):
#         """Ensures fake compound operators are split into individual tokens."""
#         source_code = "=> =<"
#         with StreamReader.from_string(source_code) as reader:
#             lexer = Lexer(reader)
            
#             self.assertEqual(lexer.get_next_token().type, TokenType.ASSIGN)       # =
#             self.assertEqual(lexer.get_next_token().type, TokenType.GREATER)      # >
            
#             self.assertEqual(lexer.get_next_token().type, TokenType.ASSIGN)       # =
#             self.assertEqual(lexer.get_next_token().type, TokenType.LESS)         # <

#             self.assertEqual(lexer.get_next_token().type, TokenType.EOF)

#     def test_operators_maximal_munch(self):
#         """Tests ambiguous operator sequences glued together without spaces."""
        
#         source_code = "+== !=== >=> ++"
#         with StreamReader.from_string(source_code) as reader:
#             lexer = Lexer(reader)
            
#             self.assertEqual(lexer.get_next_token().type, TokenType.PLUS_ASSIGN)
#             self.assertEqual(lexer.get_next_token().type, TokenType.ASSIGN)
            
#             self.assertEqual(lexer.get_next_token().type, TokenType.NEQ)
#             self.assertEqual(lexer.get_next_token().type, TokenType.EQ)
            
#             self.assertEqual(lexer.get_next_token().type, TokenType.GREATER_EQ)
#             self.assertEqual(lexer.get_next_token().type, TokenType.GREATER)

#             self.assertEqual(lexer.get_next_token().type, TokenType.PLUS)
#             self.assertEqual(lexer.get_next_token().type, TokenType.PLUS)

#     def test_operators_no_spaces(self):
#         """Tests operators glued directly to variables, numbers, and punctuation."""
        
#         source_code = "if(x>=-10.5){y+=1;}"
#         with StreamReader.from_string(source_code) as reader:
#             lexer = Lexer(reader)
            
#             self.assertEqual(lexer.get_next_token().type, TokenType.KEYWORD)       # if
#             self.assertEqual(lexer.get_next_token().type, TokenType.LPAREN)        # (
#             self.assertEqual(lexer.get_next_token().type, TokenType.IDENTIFIER)    # x
#             self.assertEqual(lexer.get_next_token().type, TokenType.GREATER_EQ)    # >=
#             self.assertEqual(lexer.get_next_token().type, TokenType.MINUS)         # -
#             self.assertEqual(lexer.get_next_token().value, 10.5)                   # 10.5
#             self.assertEqual(lexer.get_next_token().type, TokenType.RPAREN)        # )
#             self.assertEqual(lexer.get_next_token().type, TokenType.LBRACE)        # {
#             self.assertEqual(lexer.get_next_token().type, TokenType.IDENTIFIER)    # y
#             self.assertEqual(lexer.get_next_token().type, TokenType.PLUS_ASSIGN)   # +=
#             self.assertEqual(lexer.get_next_token().value, 1)                      # 1
#             self.assertEqual(lexer.get_next_token().type, TokenType.SEMICOLON)     # ;
#             self.assertEqual(lexer.get_next_token().type, TokenType.RBRACE)        # }

#     def test_punctuation_tokens_isolated(self):
#         """Tests that all basic punctuation symbols are recognized in isolation."""
#         source_code = "( ) { } , ; ."
#         with StreamReader.from_string(source_code) as reader:
#             lexer = Lexer(reader)

#             self.assertEqual(lexer.get_next_token().type, TokenType.LPAREN)    # (
#             self.assertEqual(lexer.get_next_token().type, TokenType.RPAREN)    # )
#             self.assertEqual(lexer.get_next_token().type, TokenType.LBRACE)    # {
#             self.assertEqual(lexer.get_next_token().type, TokenType.RBRACE)    # }
#             self.assertEqual(lexer.get_next_token().type, TokenType.COMMA)     # ,
#             self.assertEqual(lexer.get_next_token().type, TokenType.SEMICOLON) # ;
#             self.assertEqual(lexer.get_next_token().type, TokenType.DOT)       # .
#             self.assertEqual(lexer.get_next_token().type, TokenType.EOF)

#     def test_method_chaining_punctuation(self):
#         """Tests dense punctuation in method chaining contexts, extremely common in Loon."""
#         source_code = "$.files.each();"
#         with StreamReader.from_string(source_code) as reader:
#             lexer = Lexer(reader)
#             self.assertEqual(lexer.get_next_token().type, TokenType.IDENTIFIER)    # $
#             self.assertEqual(lexer.get_next_token().type, TokenType.DOT)           # .
#             self.assertEqual(lexer.get_next_token().type, TokenType.IDENTIFIER)    # files
#             self.assertEqual(lexer.get_next_token().type, TokenType.DOT)           # .
#             self.assertEqual(lexer.get_next_token().type, TokenType.IDENTIFIER)    # each
#             self.assertEqual(lexer.get_next_token().type, TokenType.LPAREN)        # (
#             self.assertEqual(lexer.get_next_token().type, TokenType.RPAREN)        # )
#             self.assertEqual(lexer.get_next_token().type, TokenType.SEMICOLON)     # ;

#     def test_standard_numbers(self):
#         """Tests standard integer and float tokenization, including valid zero handling."""
#         source_code = "0 123 3.14 0.005 0.0"
#         with StreamReader.from_string(source_code) as reader:
#             lexer = Lexer(reader)

#             token1 = lexer.get_next_token()
#             self.assertEqual(token1.value, 0)
#             self.assertEqual(token1.type, TokenType.INT_LITERAL)

#             token2 = lexer.get_next_token()
#             self.assertEqual(token2.value, 123)
#             self.assertEqual(token2.type, TokenType.INT_LITERAL)

#             token3 = lexer.get_next_token()
#             self.assertEqual(token3.value, 3.14)
#             self.assertEqual(token3.type, TokenType.FLOAT_LITERAL)

#             token4 = lexer.get_next_token()
#             self.assertEqual(token4.value, 0.005)
#             self.assertEqual(token4.type, TokenType.FLOAT_LITERAL)

#             token5 = lexer.get_next_token()
#             self.assertEqual(token5.value, 0.0)
#             self.assertEqual(token5.type, TokenType.FLOAT_LITERAL)
            
#             self.assertEqual(lexer.get_next_token().type, TokenType.EOF)

#     def test_number_leading_zero_raises_exception(self):
#         """Ensures that numbers with leading zeros (e.g., 0123) raises an exception."""
#         with StreamReader.from_string("0123") as reader:
#             lexer = Lexer(reader)
#             with self.assertRaises(ValueError) as context:
#                 lexer.get_next_token()
#             self.assertIn("Numbers cannot have leading zeros", str(context.exception))

#         with StreamReader.from_string("007") as reader:
#             lexer = Lexer(reader)
#             with self.assertRaises(ValueError) as context:
#                 lexer.get_next_token()
#             self.assertIn("Numbers cannot have leading zeros", str(context.exception))

#     def test_number_edge_dots(self):
#         """Tests numbers that start or end with a dot, enforcing the digit-first rule."""
#         source_code = ".5 3."
#         with StreamReader.from_string(source_code) as reader:
#             lexer = Lexer(reader)
            
#             token1 = lexer.get_next_token()
#             self.assertEqual(token1.type, TokenType.DOT)

#             token2 = lexer.get_next_token()
#             self.assertEqual(token2.type, TokenType.INT_LITERAL)
#             self.assertEqual(token2.value, 5)
            
#             token3 = lexer.get_next_token()
#             self.assertEqual(token3.type, TokenType.INT_LITERAL)
#             self.assertEqual(token3.value, 3)

#             token4 = lexer.get_next_token()
#             self.assertEqual(token4.type, TokenType.DOT)

#     def test_number_multiple_dots_are_split(self):
#         """Tests lexer behavior when encountering multiple dots."""
#         with StreamReader.from_string("3.14.15") as reader:
#             lexer = Lexer(reader)
            
#             token1 = lexer.get_next_token()
#             self.assertEqual(token1.type, TokenType.FLOAT_LITERAL)
#             self.assertEqual(token1.value, 3.14)
            
#             token2 = lexer.get_next_token()
#             self.assertEqual(token2.type, TokenType.DOT)
#             self.assertEqual(token2.value, ".")
            
#             token3 = lexer.get_next_token()
#             self.assertEqual(token3.type, TokenType.INT_LITERAL)
#             self.assertEqual(token3.value, 15)

#     def test_strings_escapes_and_unknown_escapes(self):
#         """Tests standard escapes and ensures unknown escapes (like \\q) are parsed literally."""
        
#         source_code = r'"hello" "line\nbreak" "esc\"quote" "unknown \q escape"'
#         with StreamReader.from_string(source_code) as reader:
#             lexer = Lexer(reader)

#             self.assertEqual(lexer.get_next_token().value, "hello")
#             self.assertEqual(lexer.get_next_token().value, "line\nbreak") 
#             self.assertEqual(lexer.get_next_token().value, 'esc"quote') 
#             self.assertEqual(lexer.get_next_token().value, r'unknown \q escape') 
#             self.assertEqual(lexer.get_next_token().type, TokenType.EOF)

#     def test_string_unterminated_errors(self):
#         """Tests that unterminated strings (EOF or newline) properly raise exceptions."""
        
#         with StreamReader.from_string('"multi \n line"') as reader1:
#             lexer1 = Lexer(reader1)
#             with self.assertRaises(ValueError) as context1:
#                 lexer1.get_next_token()
#             self.assertIn("Strings cannot span multiple lines", str(context1.exception))
            
#         with StreamReader.from_string('"never closed') as reader2:
#             lexer2 = Lexer(reader2)
#             with self.assertRaises(ValueError) as context2:
#                 lexer2.get_next_token()
#             self.assertIn("Unterminated string at end of file", str(context2.exception))

#     def test_string_empty_and_escape_newline(self):
#         """Verifies empty strings and ensures \\n is converted to a real newline character."""
#         source_code = r'"" "123\n123"'
#         with StreamReader.from_string(source_code) as reader:
#             lexer = Lexer(reader)
            
#             token1 = lexer.get_next_token()
#             self.assertEqual(token1.type, TokenType.STRING_LITERAL)
#             self.assertEqual(token1.value, "")
            
#             token2 = lexer.get_next_token()
#             self.assertEqual(token2.type, TokenType.STRING_LITERAL)
#             self.assertEqual(token2.value, "123\n123")
#             self.assertEqual(len(token2.value), 7)

# if __name__ == '__main__':
#     unittest.main()
