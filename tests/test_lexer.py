import unittest
from tokens import Token, TokenType
from lexer import Lexer
from stream_reader import StreamReader


class TestLexer(unittest.TestCase):

    def test_line_and_column_tracking(self):
        source_code = "var1\n    var2\n\nvar3"
        with StreamReader.from_string(source_code) as reader:
            lexer = Lexer(reader)

            token1 = lexer.get_next_token()
            self.assertEqual(token1.value, "var1")
            self.assertEqual(token1.line, 1)
            self.assertEqual(token1.column, 1)
            self.assertEqual(token1.offset, 0)

            token2 = lexer.get_next_token()
            self.assertEqual(token2.value, "var2")
            self.assertEqual(token2.line, 2)
            self.assertEqual(token2.column, 5)
            self.assertEqual(token2.offset, 9)

            token3 = lexer.get_next_token()
            self.assertEqual(token3.value, "var3")
            self.assertEqual(token3.line, 4)
            self.assertEqual(token3.column, 1)
            self.assertEqual(token3.offset, 15)

            token4 = lexer.get_next_token()
            self.assertEqual(token4.type, TokenType.EOF)

    def test_whitespace_skip(self):
        # Whitespace only
        with StreamReader.from_string("   \n \t \t \n \n  ") as reader:
            lexer = Lexer(reader)
            token = lexer.get_next_token()
            self.assertEqual(token.type, TokenType.EOF)

        # Trailing whitespace
        with StreamReader.from_string("var2   \t \n \n") as reader:
            lexer = Lexer(reader)
            self.assertEqual(lexer.get_next_token().value, "var2")
            self.assertEqual(lexer.get_next_token().type, TokenType.EOF)

        messy_code = "a \n \t  # some comment\n\n  # \n \t b"
        with StreamReader.from_string(messy_code) as reader:
            lexer = Lexer(reader)
            self.assertEqual(lexer.get_next_token().value, "a")
            self.assertEqual(lexer.get_next_token().value, "b")
            self.assertEqual(lexer.get_next_token().type, TokenType.EOF)
        
    def test_are_comments_ignored(self):
        source_code = "var1 # this is a comment\nvar2"
        with StreamReader.from_string(source_code) as reader:
            lexer = Lexer(reader)

            token1 = lexer.get_next_token()
            self.assertEqual(token1.value, "var1")

            token2 = lexer.get_next_token()
            self.assertEqual(token2.value, "var2")
            self.assertEqual(token2.line, 2) 

            self.assertEqual(lexer.get_next_token().type, TokenType.EOF)

    def test_complicated_comments(self):
        # Comment at the end of the file without '\n' character
        with StreamReader.from_string("var1 = 10 # end") as reader:
            lexer = Lexer(reader)
            self.assertEqual(lexer.get_next_token().value, "var1")
            self.assertEqual(lexer.get_next_token().type, TokenType.ASSIGN)
            self.assertEqual(lexer.get_next_token().value, 10)
            self.assertEqual(lexer.get_next_token().type, TokenType.EOF)

        # Comment without space
        with StreamReader.from_string("123#somecommentwithoutspace\nvar2") as reader:
            lexer = Lexer(reader)
            self.assertEqual(lexer.get_next_token().value, 123)
            self.assertEqual(lexer.get_next_token().value, "var2")

        # Empty comments
        with StreamReader.from_string("#\n##\n# if while \"string\"\nvar3") as reader:
            lexer = Lexer(reader)
            self.assertEqual(lexer.get_next_token().value, "var3")
            self.assertEqual(lexer.get_next_token().type, TokenType.EOF)

        # '#' inside quotes
        with StreamReader.from_string('"text # not a comment" # real comment') as reader:
            lexer = Lexer(reader)
            self.assertEqual(lexer.get_next_token().value, "text # not a comment")
            self.assertEqual(lexer.get_next_token().type, TokenType.EOF)

    def test_dollar_sign_splits_alphanumeric_identifiers(self):
        """Ensures that the '$' character properly interrupts and splits standard identifiers."""
        with StreamReader.from_string("my_$variable") as reader:
            lexer = Lexer(reader)
            self.assertEqual(lexer.get_next_token().value, "my_")
            self.assertEqual(lexer.get_next_token().value, "$")
            self.assertEqual(lexer.get_next_token().value, "variable")

        with StreamReader.from_string("$Variable2") as reader:
            lexer = Lexer(reader)
            self.assertEqual(lexer.get_next_token().value, "$")
            self.assertEqual(lexer.get_next_token().value, "Variable2")

        with StreamReader.from_string("variable$") as reader:
            lexer = Lexer(reader)
            self.assertEqual(lexer.get_next_token().value, "variable")
            self.assertEqual(lexer.get_next_token().value, "$")

    def test_dollar_sign_with_punctuation_and_operators(self):
        """Tests the '$' reference variable in a realistic method call context."""
        with StreamReader.from_string("($.size > 10)") as reader:
            lexer = Lexer(reader)
            self.assertEqual(lexer.get_next_token().type, TokenType.LPAREN)
            self.assertEqual(lexer.get_next_token().value, "$")
            self.assertEqual(lexer.get_next_token().type, TokenType.DOT)
            self.assertEqual(lexer.get_next_token().value, "size")
            self.assertEqual(lexer.get_next_token().type, TokenType.GREATER)
            self.assertEqual(lexer.get_next_token().type, TokenType.INT_LITERAL)
            self.assertEqual(lexer.get_next_token().type, TokenType.RPAREN)

    def test_multiple_consecutive_dollar_signs(self):
        """Ensures consecutive '$' characters are parsed as individual tokens."""
        with StreamReader.from_string("$$$") as reader:
            lexer = Lexer(reader)
            for _ in range(3):
                token = lexer.get_next_token()
                self.assertEqual(token.type, TokenType.IDENTIFIER)
                self.assertEqual(token.value, "$")
            self.assertEqual(lexer.get_next_token().type, TokenType.EOF)

    def test_dollar_sign_ignored_inside_strings_and_comments(self):
        """Verifies that '$' does not break string literals or get parsed inside comments."""
        code = '"cost: $100" # $ is ignored\n$'
        with StreamReader.from_string(code) as reader:
            lexer = Lexer(reader)
            
            token1 = lexer.get_next_token()
            self.assertEqual(token1.type, TokenType.STRING_LITERAL)
            self.assertEqual(token1.value, "cost: $100")
            
            token2 = lexer.get_next_token()
            self.assertEqual(token2.type, TokenType.IDENTIFIER)
            self.assertEqual(token2.value, "$")
            
            self.assertEqual(lexer.get_next_token().type, TokenType.EOF)

    def test_basic_identifiers_and_keywords(self):
        """Tests standard tokenization of variables, keywords, and boolean literals."""
        source_code = "my_variable123 if int true"
        with StreamReader.from_string(source_code) as reader:
            lexer = Lexer(reader)

            token1 = lexer.get_next_token()
            self.assertEqual(token1.type, TokenType.IDENTIFIER)
            self.assertEqual(token1.value, "my_variable123")
            
            token2 = lexer.get_next_token()
            self.assertEqual(token2.type, TokenType.KEYWORD)
            self.assertEqual(token2.value, "if")
            
            token3 = lexer.get_next_token()
            self.assertEqual(token3.type, TokenType.TYPE_KEYWORD)
            self.assertEqual(token3.value, "int")
            
            token4 = lexer.get_next_token()
            self.assertEqual(token4.type, TokenType.BOOL_LITERAL)
            self.assertEqual(token4.value, True)

    def test_keywords_case_sensitivity_and_embedded_keywords(self):
        """Ensures language is case-sensitive and embedded keywords are treated as identifiers."""
        source_code = "IF True Int if_var true123"
        with StreamReader.from_string(source_code) as reader:
            lexer = Lexer(reader)

            self.assertEqual(lexer.get_next_token().type, TokenType.IDENTIFIER) # IF
            self.assertEqual(lexer.get_next_token().type, TokenType.IDENTIFIER) # True
            self.assertEqual(lexer.get_next_token().type, TokenType.IDENTIFIER) # Int
            self.assertEqual(lexer.get_next_token().type, TokenType.IDENTIFIER) # if_var
            self.assertEqual(lexer.get_next_token().type, TokenType.IDENTIFIER) # true123
            self.assertEqual(lexer.get_next_token().type, TokenType.EOF)

    def test_identifier_length_limit(self):
        """Tests the 255-character length limit for identifiers."""
        # Exactly 255 characters
        valid_id = "a" * 255
        with StreamReader.from_string(valid_id) as reader:
            lexer = Lexer(reader)
            token = lexer.get_next_token()
            self.assertEqual(token.type, TokenType.IDENTIFIER)
            self.assertEqual(token.value, valid_id)

        # 256 characters, should raise an exception
        invalid_id = "a" * 256
        with StreamReader.from_string(invalid_id) as reader:
            lexer = Lexer(reader)
            with self.assertRaises(ValueError) as context:
                lexer.get_next_token()
            self.assertIn("exceeds maximum length of 255 characters", str(context.exception))

    def test_identifier_exceeding_length_consumes_all_invalid_characters(self):
        """Ensures that oversized identifiers are fully skipped to avoid cascading errors."""
        too_long_id = "a" * 700
        source_code = f"{too_long_id} valid_var"
        
        with StreamReader.from_string(source_code) as reader:
            lexer = Lexer(reader)
            
            with self.assertRaises(ValueError) as context:
                lexer.get_next_token()
            self.assertIn("exceeds maximum length of 255 characters", str(context.exception))
            
            next_token = lexer.get_next_token()
            self.assertEqual(next_token.type, TokenType.IDENTIFIER)
            self.assertEqual(next_token.value, "valid_var")

    def test_invalid_identifier_starts_and_illegal_characters(self):
        """Verifies that identifiers cannot start with numbers/underscores and blocks illegal characters."""
        # '@' is not allowed
        with StreamReader.from_string("my_var @ another_var") as reader1:
            lexer1 = Lexer(reader1)
            lexer1.get_next_token()
            
            with self.assertRaises(ValueError) as context1:
                lexer1.get_next_token()
            self.assertIn("Unexpected character '@'", str(context1.exception))
            
            self.assertEqual(lexer1.get_next_token().value, "another_var")

        # identifier starts with a number
        with StreamReader.from_string("123badVar if") as reader2:
            lexer2 = Lexer(reader2)
            
            with self.assertRaises(ValueError) as context2:
                lexer2.get_next_token()
            self.assertIn("Invalid numeric literal or identifier starting with a digit", str(context2.exception))
            
            next_token = lexer2.get_next_token()
            self.assertEqual(next_token.type, TokenType.KEYWORD)
            self.assertEqual(next_token.value, "if")
                
        # identifier starts with '_' 
        with StreamReader.from_string("_badVar") as reader3:
            lexer3 = Lexer(reader3)
            with self.assertRaises(ValueError) as context3:
                lexer3.get_next_token()
            self.assertIn("Unexpected character '_'", str(context3.exception))

    def test_valid_operators(self):
        """Tests that all valid operators defined in the language are tokenized correctly."""
        source_code = "= == + += - -= * *= / /= < <= > >= ! !="
        with StreamReader.from_string(source_code) as reader:
            lexer = Lexer(reader)

            self.assertEqual(lexer.get_next_token().type, TokenType.ASSIGN)       # =
            self.assertEqual(lexer.get_next_token().type, TokenType.EQ)           # ==
            
            self.assertEqual(lexer.get_next_token().type, TokenType.PLUS)         # +
            self.assertEqual(lexer.get_next_token().type, TokenType.PLUS_ASSIGN)  # +=
            
            self.assertEqual(lexer.get_next_token().type, TokenType.MINUS)        # -
            self.assertEqual(lexer.get_next_token().type, TokenType.MINUS_ASSIGN) # -=

            self.assertEqual(lexer.get_next_token().type, TokenType.MUL)          # *
            self.assertEqual(lexer.get_next_token().type, TokenType.MUL_ASSIGN)   # *=

            self.assertEqual(lexer.get_next_token().type, TokenType.DIV)          # /
            self.assertEqual(lexer.get_next_token().type, TokenType.DIV_ASSIGN)   # /=
            
            self.assertEqual(lexer.get_next_token().type, TokenType.LESS)         # <
            self.assertEqual(lexer.get_next_token().type, TokenType.LESS_EQ)      # <=

            self.assertEqual(lexer.get_next_token().type, TokenType.GREATER)      # >
            self.assertEqual(lexer.get_next_token().type, TokenType.GREATER_EQ)   # >=

            self.assertEqual(lexer.get_next_token().type, TokenType.NOT)          # !
            self.assertEqual(lexer.get_next_token().type, TokenType.NEQ)          # !=

            self.assertEqual(lexer.get_next_token().type, TokenType.EOF)

    def test_invalid_operator_combinations_are_split(self):
        """Ensures fake compound operators are split into individual tokens."""
        source_code = "=> =<"
        with StreamReader.from_string(source_code) as reader:
            lexer = Lexer(reader)
            
            self.assertEqual(lexer.get_next_token().type, TokenType.ASSIGN)       # =
            self.assertEqual(lexer.get_next_token().type, TokenType.GREATER)      # >
            
            self.assertEqual(lexer.get_next_token().type, TokenType.ASSIGN)       # =
            self.assertEqual(lexer.get_next_token().type, TokenType.LESS)         # <

            self.assertEqual(lexer.get_next_token().type, TokenType.EOF)

    def test_operators_maximal_munch(self):
        """Tests ambiguous operator sequences glued together without spaces."""
        
        source_code = "+== !=== >=> ++"
        with StreamReader.from_string(source_code) as reader:
            lexer = Lexer(reader)
            
            self.assertEqual(lexer.get_next_token().type, TokenType.PLUS_ASSIGN)
            self.assertEqual(lexer.get_next_token().type, TokenType.ASSIGN)
            
            self.assertEqual(lexer.get_next_token().type, TokenType.NEQ)
            self.assertEqual(lexer.get_next_token().type, TokenType.EQ)
            
            self.assertEqual(lexer.get_next_token().type, TokenType.GREATER_EQ)
            self.assertEqual(lexer.get_next_token().type, TokenType.GREATER)

            self.assertEqual(lexer.get_next_token().type, TokenType.PLUS)
            self.assertEqual(lexer.get_next_token().type, TokenType.PLUS)

    def test_operators_no_spaces(self):
        """Tests operators glued directly to variables, numbers, and punctuation."""
        
        source_code = "if(x>=-10.5){y+=1;}"
        with StreamReader.from_string(source_code) as reader:
            lexer = Lexer(reader)
            
            self.assertEqual(lexer.get_next_token().type, TokenType.KEYWORD)       # if
            self.assertEqual(lexer.get_next_token().type, TokenType.LPAREN)        # (
            self.assertEqual(lexer.get_next_token().type, TokenType.IDENTIFIER)    # x
            self.assertEqual(lexer.get_next_token().type, TokenType.GREATER_EQ)    # >=
            self.assertEqual(lexer.get_next_token().type, TokenType.MINUS)         # -
            self.assertEqual(lexer.get_next_token().value, 10.5)                   # 10.5
            self.assertEqual(lexer.get_next_token().type, TokenType.RPAREN)        # )
            self.assertEqual(lexer.get_next_token().type, TokenType.LBRACE)        # {
            self.assertEqual(lexer.get_next_token().type, TokenType.IDENTIFIER)    # y
            self.assertEqual(lexer.get_next_token().type, TokenType.PLUS_ASSIGN)   # +=
            self.assertEqual(lexer.get_next_token().value, 1)                      # 1
            self.assertEqual(lexer.get_next_token().type, TokenType.SEMICOLON)     # ;
            self.assertEqual(lexer.get_next_token().type, TokenType.RBRACE)        # }

    def test_punctuation_tokens_isolated(self):
        """Tests that all basic punctuation symbols are recognized in isolation."""
        source_code = "( ) { } , ; ."
        with StreamReader.from_string(source_code) as reader:
            lexer = Lexer(reader)

            self.assertEqual(lexer.get_next_token().type, TokenType.LPAREN)    # (
            self.assertEqual(lexer.get_next_token().type, TokenType.RPAREN)    # )
            self.assertEqual(lexer.get_next_token().type, TokenType.LBRACE)    # {
            self.assertEqual(lexer.get_next_token().type, TokenType.RBRACE)    # }
            self.assertEqual(lexer.get_next_token().type, TokenType.COMMA)     # ,
            self.assertEqual(lexer.get_next_token().type, TokenType.SEMICOLON) # ;
            self.assertEqual(lexer.get_next_token().type, TokenType.DOT)       # .
            self.assertEqual(lexer.get_next_token().type, TokenType.EOF)

    def test_method_chaining_punctuation(self):
        """Tests dense punctuation in method chaining contexts, extremely common in Loon."""
        source_code = "$.files.each();"
        with StreamReader.from_string(source_code) as reader:
            lexer = Lexer(reader)
            self.assertEqual(lexer.get_next_token().type, TokenType.IDENTIFIER)    # $
            self.assertEqual(lexer.get_next_token().type, TokenType.DOT)           # .
            self.assertEqual(lexer.get_next_token().type, TokenType.IDENTIFIER)    # files
            self.assertEqual(lexer.get_next_token().type, TokenType.DOT)           # .
            self.assertEqual(lexer.get_next_token().type, TokenType.IDENTIFIER)    # each
            self.assertEqual(lexer.get_next_token().type, TokenType.LPAREN)        # (
            self.assertEqual(lexer.get_next_token().type, TokenType.RPAREN)        # )
            self.assertEqual(lexer.get_next_token().type, TokenType.SEMICOLON)     # ;

    def test_standard_numbers(self):
        """Tests standard integer and float tokenization, including valid zero handling."""
        source_code = "0 123 3.14 0.005 0.0"
        with StreamReader.from_string(source_code) as reader:
            lexer = Lexer(reader)

            token1 = lexer.get_next_token()
            self.assertEqual(token1.value, 0)
            self.assertEqual(token1.type, TokenType.INT_LITERAL)

            token2 = lexer.get_next_token()
            self.assertEqual(token2.value, 123)
            self.assertEqual(token2.type, TokenType.INT_LITERAL)

            token3 = lexer.get_next_token()
            self.assertEqual(token3.value, 3.14)
            self.assertEqual(token3.type, TokenType.FLOAT_LITERAL)

            token4 = lexer.get_next_token()
            self.assertEqual(token4.value, 0.005)
            self.assertEqual(token4.type, TokenType.FLOAT_LITERAL)

            token5 = lexer.get_next_token()
            self.assertEqual(token5.value, 0.0)
            self.assertEqual(token5.type, TokenType.FLOAT_LITERAL)
            
            self.assertEqual(lexer.get_next_token().type, TokenType.EOF)

    def test_number_leading_zero_raises_exception(self):
        """Ensures that numbers with leading zeros (e.g., 0123) raises an exception."""
        with StreamReader.from_string("0123") as reader:
            lexer = Lexer(reader)
            with self.assertRaises(ValueError) as context:
                lexer.get_next_token()
            self.assertIn("Numbers cannot have leading zeros", str(context.exception))

        with StreamReader.from_string("007") as reader:
            lexer = Lexer(reader)
            with self.assertRaises(ValueError) as context:
                lexer.get_next_token()
            self.assertIn("Numbers cannot have leading zeros", str(context.exception))

    def test_number_edge_dots(self):
        """Tests numbers that start or end with a dot, enforcing the digit-first rule."""
        source_code = ".5 3."
        with StreamReader.from_string(source_code) as reader:
            lexer = Lexer(reader)
            
            token1 = lexer.get_next_token()
            self.assertEqual(token1.type, TokenType.DOT)

            token2 = lexer.get_next_token()
            self.assertEqual(token2.type, TokenType.INT_LITERAL)
            self.assertEqual(token2.value, 5)
            
            token3 = lexer.get_next_token()
            self.assertEqual(token3.type, TokenType.INT_LITERAL)
            self.assertEqual(token3.value, 3)

            token4 = lexer.get_next_token()
            self.assertEqual(token4.type, TokenType.DOT)

    def test_number_multiple_dots_are_split(self):
        """Tests lexer behavior when encountering multiple dots."""
        with StreamReader.from_string("3.14.15") as reader:
            lexer = Lexer(reader)
            
            token1 = lexer.get_next_token()
            self.assertEqual(token1.type, TokenType.FLOAT_LITERAL)
            self.assertEqual(token1.value, 3.14)
            
            token2 = lexer.get_next_token()
            self.assertEqual(token2.type, TokenType.DOT)
            self.assertEqual(token2.value, ".")
            
            token3 = lexer.get_next_token()
            self.assertEqual(token3.type, TokenType.INT_LITERAL)
            self.assertEqual(token3.value, 15)

    def test_strings_escapes_and_unknown_escapes(self):
        """Tests standard escapes and ensures unknown escapes (like \\q) are parsed literally."""
        
        source_code = r'"hello" "line\nbreak" "esc\"quote" "unknown \q escape"'
        with StreamReader.from_string(source_code) as reader:
            lexer = Lexer(reader)

            self.assertEqual(lexer.get_next_token().value, "hello")
            self.assertEqual(lexer.get_next_token().value, "line\nbreak") 
            self.assertEqual(lexer.get_next_token().value, 'esc"quote') 
            self.assertEqual(lexer.get_next_token().value, r'unknown \q escape') 
            self.assertEqual(lexer.get_next_token().type, TokenType.EOF)

    def test_string_unterminated_errors(self):
        """Tests that unterminated strings (EOF or newline) properly raise exceptions."""
        
        with StreamReader.from_string('"multi \n line"') as reader1:
            lexer1 = Lexer(reader1)
            with self.assertRaises(ValueError) as context1:
                lexer1.get_next_token()
            self.assertIn("Strings cannot span multiple lines", str(context1.exception))
            
        with StreamReader.from_string('"never closed') as reader2:
            lexer2 = Lexer(reader2)
            with self.assertRaises(ValueError) as context2:
                lexer2.get_next_token()
            self.assertIn("Unterminated string at end of file", str(context2.exception))

    def test_string_empty_and_escape_newline(self):
        """Verifies empty strings and ensures \\n is converted to a real newline character."""
        source_code = r'"" "123\n123"'
        with StreamReader.from_string(source_code) as reader:
            lexer = Lexer(reader)
            
            token1 = lexer.get_next_token()
            self.assertEqual(token1.type, TokenType.STRING_LITERAL)
            self.assertEqual(token1.value, "")
            
            token2 = lexer.get_next_token()
            self.assertEqual(token2.type, TokenType.STRING_LITERAL)
            self.assertEqual(token2.value, "123\n123")
            self.assertEqual(len(token2.value), 7)

if __name__ == '__main__':
    unittest.main()
