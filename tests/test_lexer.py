import unittest
from lexer.tokens import TokenType
from lexer.lexer import Lexer
from lexer.stream_reader import StreamReader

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

    def test_all_operators(self):
        source_code = "= == + += - -= * *= / /= < <= > >= ! !="
        with StreamReader.from_string(source_code) as reader:
            lexer = Lexer(reader)
            self.assert_next_token(lexer, TokenType.ASSIGN, "=")
            self.assert_next_token(lexer, TokenType.EQ, "==")
            self.assert_next_token(lexer, TokenType.PLUS, "+")
            self.assert_next_token(lexer, TokenType.PLUS_ASSIGN, "+=")
            self.assert_next_token(lexer, TokenType.MINUS, "-")
            self.assert_next_token(lexer, TokenType.MINUS_ASSIGN, "-=")
            self.assert_next_token(lexer, TokenType.MUL, "*")
            self.assert_next_token(lexer, TokenType.MUL_ASSIGN, "*=")
            self.assert_next_token(lexer, TokenType.DIV, "/")
            self.assert_next_token(lexer, TokenType.DIV_ASSIGN, "/=")
            self.assert_next_token(lexer, TokenType.LESS, "<")
            self.assert_next_token(lexer, TokenType.LESS_EQ, "<=")
            self.assert_next_token(lexer, TokenType.GREATER, ">")
            self.assert_next_token(lexer, TokenType.GREATER_EQ, ">=")
            self.assert_next_token(lexer, TokenType.NOT, "!")
            self.assert_next_token(lexer, TokenType.NEQ, "!=")
            self.assert_next_token(lexer, TokenType.EOF, "")

    def test_operators_maximal_munch(self):
        source_code = "=> =< +== !=== >=> ++--"
        with StreamReader.from_string(source_code) as reader:
            lexer = Lexer(reader)
            self.assert_next_token(lexer, TokenType.ASSIGN, "=")
            self.assert_next_token(lexer, TokenType.GREATER, ">")
            self.assert_next_token(lexer, TokenType.ASSIGN, "=")
            self.assert_next_token(lexer, TokenType.LESS, "<")
            self.assert_next_token(lexer, TokenType.PLUS_ASSIGN, "+=")
            self.assert_next_token(lexer, TokenType.ASSIGN, "=")
            self.assert_next_token(lexer, TokenType.NEQ, "!=")
            self.assert_next_token(lexer, TokenType.EQ, "==")
            self.assert_next_token(lexer, TokenType.GREATER_EQ, ">=")
            self.assert_next_token(lexer, TokenType.GREATER, ">")
            self.assert_next_token(lexer, TokenType.PLUS, "+")
            self.assert_next_token(lexer, TokenType.PLUS, "+")
            self.assert_next_token(lexer, TokenType.MINUS, "-")
            self.assert_next_token(lexer, TokenType.MINUS, "-")
            self.assert_next_token(lexer, TokenType.EOF, "")

    def test_operators_no_spaces(self):
        source_code = "if(x>=-10.5){y+=1;}"
        with StreamReader.from_string(source_code) as reader:
            lexer = Lexer(reader)
            self.assert_next_token(lexer, TokenType.IF, "if")
            self.assert_next_token(lexer, TokenType.LPAREN, "(")
            self.assert_next_token(lexer, TokenType.IDENTIFIER, "x")
            self.assert_next_token(lexer, TokenType.GREATER_EQ, ">=")
            self.assert_next_token(lexer, TokenType.MINUS, "-")
            self.assert_next_token(lexer, TokenType.FLOAT_LITERAL, 10.5)
            self.assert_next_token(lexer, TokenType.RPAREN, ")")
            self.assert_next_token(lexer, TokenType.LBRACE, "{")
            self.assert_next_token(lexer, TokenType.IDENTIFIER, "y")
            self.assert_next_token(lexer, TokenType.PLUS_ASSIGN, "+=")
            self.assert_next_token(lexer, TokenType.INT_LITERAL, 1)
            self.assert_next_token(lexer, TokenType.SEMICOLON, ";")
            self.assert_next_token(lexer, TokenType.RBRACE, "}")
            self.assert_next_token(lexer, TokenType.EOF, "")

    def test_punctuation_tokens_isolated(self):
        source_code = "( ) { } , ; ."
        with StreamReader.from_string(source_code) as reader:
            lexer = Lexer(reader)
            self.assert_next_token(lexer, TokenType.LPAREN, "(")
            self.assert_next_token(lexer, TokenType.RPAREN, ")")
            self.assert_next_token(lexer, TokenType.LBRACE, "{")
            self.assert_next_token(lexer, TokenType.RBRACE, "}")
            self.assert_next_token(lexer, TokenType.COMMA, ",")
            self.assert_next_token(lexer, TokenType.SEMICOLON, ";")
            self.assert_next_token(lexer, TokenType.DOT, ".")
            self.assert_next_token(lexer, TokenType.EOF, "")

    def test_standard_numbers(self):
        """Tests standard integer and float tokenization, including valid zero handling."""
        source_code = "0 123 3.14 0.005 0.0"
        with StreamReader.from_string(source_code) as reader:
            lexer = Lexer(reader)

            self.assert_next_token(lexer, TokenType.INT_LITERAL, 0)
            self.assert_next_token(lexer, TokenType.INT_LITERAL, 123)
            self.assert_next_token(lexer, TokenType.FLOAT_LITERAL, 3.14)
            self.assert_next_token(lexer, TokenType.FLOAT_LITERAL, 0.005)
            self.assert_next_token(lexer, TokenType.FLOAT_LITERAL, 0.0)
            self.assert_next_token(lexer, TokenType.EOF)

    def test_number_edge_dots_and_multiple_dots(self):
        source_code = ".5 3. 3.14.15"
        with StreamReader.from_string(source_code) as reader:
            lexer = Lexer(reader)
            
            self.assert_next_token(lexer, TokenType.DOT, ".")
            self.assert_next_token(lexer, TokenType.INT_LITERAL, 5)
            
            self.assert_next_token(lexer, TokenType.INT_LITERAL, 3)
            self.assert_next_token(lexer, TokenType.DOT, ".")
            
            self.assert_next_token(lexer, TokenType.FLOAT_LITERAL, 3.14)
            self.assert_next_token(lexer, TokenType.DOT, ".")
            self.assert_next_token(lexer, TokenType.INT_LITERAL, 15)
            
            self.assert_next_token(lexer, TokenType.EOF)

    def test_leading_zero_raises_exception(self):
        source_code = "000123"
        with StreamReader.from_string(source_code) as reader:
            lexer = Lexer(reader)
            expected_error_regex = r"\[Lexical Error\] Line 1, Column 2: Invalid numeric literal\. Numbers cannot have leading zeros"
            with self.assertRaisesRegex(ValueError, expected_error_regex):
                lexer.get_next_token()

    def test_number_multiple_dots_are_split(self):
        source_code = "3.14.15"
        with StreamReader.from_string(source_code) as reader:
            lexer = Lexer(reader)
            self.assert_next_token(lexer, TokenType.FLOAT_LITERAL, 3.14)
            self.assert_next_token(lexer, TokenType.DOT, ".")
            self.assert_next_token(lexer, TokenType.INT_LITERAL, 15)
            self.assert_next_token(lexer, TokenType.EOF, "")

    def test_integer_max_value_limit(self):
        temp_lexer = Lexer(StreamReader.from_string(""))
        max_int = temp_lexer.config.max_int_value
        
        valid_int_str = str(max_int)
        with StreamReader.from_string(valid_int_str) as reader:
            lexer = Lexer(reader)
            self.assert_next_token(lexer, TokenType.INT_LITERAL, max_int)
            
        invalid_int_str = str(max_int + 1)
        overflow_column = len(invalid_int_str)
        
        with StreamReader.from_string(invalid_int_str) as reader:
            lexer = Lexer(reader)
            expected_error_regex = rf"\[Lexical Error\] Line 1, Column {overflow_column}: Integer literal exceeds maximum allowed value"
            with self.assertRaisesRegex(ValueError, expected_error_regex):
                lexer.get_next_token()

    def test_float_significant_digits_limit(self):
        temp_lexer = Lexer(StreamReader.from_string(""))
        max_digits = temp_lexer.config.max_significant_digits
        
        int_part = "1"
        frac_part_valid = "4" * (max_digits - len(int_part))
        valid_float_str = f"{int_part}.{frac_part_valid}"
        
        with StreamReader.from_string(valid_float_str) as reader:
            lexer = Lexer(reader)
            token = lexer.get_next_token()
            self.assertEqual(token.type, TokenType.FLOAT_LITERAL)
            self.assertAlmostEqual(token.value, float(valid_float_str), places=15)

        invalid_float_str = valid_float_str + "3"
        overflow_column = len(invalid_float_str)
        
        with StreamReader.from_string(invalid_float_str) as reader:
            lexer = Lexer(reader)
            expected_error_regex = rf"\[Lexical Error\] Line 1, Column {overflow_column}: Floating point literal exceeds maximum precision"
            with self.assertRaisesRegex(ValueError, expected_error_regex):
                lexer.get_next_token()

    def test_strings_valid_escapes(self):
        source_code = r'"" "abc" "a\nb\tc\"d\\e"'
        with StreamReader.from_string(source_code) as reader:
            lexer = Lexer(reader)
            expected_escaped_string = "a\nb\tc\"d\\e"
            self.assert_next_token(lexer, TokenType.STRING_LITERAL, "")
            self.assert_next_token(lexer, TokenType.STRING_LITERAL, "abc")
            self.assert_next_token(lexer, TokenType.STRING_LITERAL, expected_escaped_string)
            self.assert_next_token(lexer, TokenType.EOF, "")

    def test_string_invalid_escape_sequence(self):
        source_code = r'"hello \q world"'
        with StreamReader.from_string(source_code) as reader:
            lexer = Lexer(reader)
            expected_error_regex = r"\[Lexical Error\] Line 1, Column 9: Invalid escape sequence '\\q'"
            with self.assertRaisesRegex(ValueError, expected_error_regex):
                lexer.get_next_token()

    def test_string_unterminated_by_newline(self):
        source_code = '"first line\nsecond line"'
        with StreamReader.from_string(source_code) as reader:
            lexer = Lexer(reader)
            expected_error_regex = r"\[Lexical Error\] Line 1, Column 12: Unterminated string\. Strings cannot span multiple lines"
            with self.assertRaisesRegex(ValueError, expected_error_regex):
                lexer.get_next_token()

    def test_string_unterminated_by_eof(self):
        source_code = '"never closed'
        with StreamReader.from_string(source_code) as reader:
            lexer = Lexer(reader)
            with self.assertRaisesRegex(ValueError, r"\[Lexical Error\] Line 1, Column 14: Unterminated string at end of file\."):
                lexer.get_next_token()

    def test_string_unterminated_by_eof_after_escape(self):
        source_code = '"a\\'
        with StreamReader.from_string(source_code) as reader:
            lexer = Lexer(reader)
            with self.assertRaisesRegex(ValueError, r"\[Lexical Error\] Line 1, Column 4: Unterminated string at end of file after escape character\."):
                lexer.get_next_token()

    def test_string_length_limit(self):
        temp_lexer = Lexer(StreamReader.from_string(""))
        limit = temp_lexer.config.max_string_length

        valid_content = "a" * limit
        valid_source = f'"{valid_content}"'
        
        with StreamReader.from_string(valid_source) as reader:
            lexer = Lexer(reader)
            self.assert_next_token(lexer, TokenType.STRING_LITERAL, valid_content)

        invalid_content = "a" * (limit + 1)
        invalid_source = f'"{invalid_content}"'
        
        overflow_column = limit + 2
        with StreamReader.from_string(invalid_source) as reader:
            lexer = Lexer(reader)
            
            expected_error_regex = rf"\[Lexical Error\] Line 1, Column {overflow_column}: String literal exceeds maximum length"
            with self.assertRaisesRegex(ValueError, expected_error_regex):
                lexer.get_next_token()

if __name__ == '__main__':
    unittest.main()
