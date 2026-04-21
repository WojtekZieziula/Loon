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

    def test_dollar_character_splits_identifiers(self):
        with StreamReader.from_string("my_$variable") as reader1:
            lexer1 = Lexer(reader1)
            self.assertEqual(lexer1.get_next_token().value, "my_")
            self.assertEqual(lexer1.get_next_token().value, "$")
            self.assertEqual(lexer1.get_next_token().value, "variable")

        with StreamReader.from_string("$Variable2") as reader2:
            lexer2 = Lexer(reader2)
            self.assertEqual(lexer2.get_next_token().value, "$")
            self.assertEqual(lexer2.get_next_token().value, "Variable2")

        with StreamReader.from_string("variable$") as reader3:
            lexer3 = Lexer(reader3)
            self.assertEqual(lexer3.get_next_token().value, "variable")
            self.assertEqual(lexer3.get_next_token().value, "$")

    def test_dollar_sign(self):
        with StreamReader.from_string("($.size > 10)") as reader:
            lexer = Lexer(reader)
            self.assertEqual(lexer.get_next_token().type, TokenType.LPAREN)
            self.assertEqual(lexer.get_next_token().value, "$")
            self.assertEqual(lexer.get_next_token().type, TokenType.DOT)
            self.assertEqual(lexer.get_next_token().value, "size")
            self.assertEqual(lexer.get_next_token().type, TokenType.GREATER)
            self.assertEqual(lexer.get_next_token().type, TokenType.INT_LITERAL)
            self.assertEqual(lexer.get_next_token().type, TokenType.RPAREN)

        # Multiplied dollar sign
        with StreamReader.from_string("$$$") as reader:
            lexer = Lexer(reader)
            for _ in range(3):
                token = lexer.get_next_token()
                self.assertEqual(token.type, TokenType.IDENTIFIER)
                self.assertEqual(token.value, "$")
            self.assertEqual(lexer.get_next_token().type, TokenType.EOF)

        # Dollar inside a comment or string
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




    def test_identifiers_and_keywords(self):
        source_code = "my_variable123 $ NaMe123 if int true"
        with StreamReader.from_string(source_code) as reader:
            lexer = Lexer(reader)

            token1 = lexer.get_next_token()
            self.assertEqual(token1.type, TokenType.IDENTIFIER)
            self.assertEqual(token1.value, "my_variable123")
            self.assertEqual(token1.offset, 0)

            token2 = lexer.get_next_token()
            self.assertEqual(token2.type, TokenType.IDENTIFIER)
            self.assertEqual(token2.value, "$")
            self.assertEqual(token2.offset, 15)

            token3 = lexer.get_next_token()
            self.assertEqual(token3.type, TokenType.IDENTIFIER)
            self.assertEqual(token3.value, "NaMe123")
            self.assertEqual(token3.offset, 17)

            token4 = lexer.get_next_token()
            self.assertEqual(token4.type, TokenType.KEYWORD)
            self.assertEqual(token4.value, "if")
            self.assertEqual(token4.offset, 25)

            token5 = lexer.get_next_token()
            self.assertEqual(token5.type, TokenType.TYPE_KEYWORD)
            self.assertEqual(token5.value, "int")
            self.assertEqual(token5.offset, 28)
            
            token6 = lexer.get_next_token()
            self.assertEqual(token6.type, TokenType.BOOL_LITERAL)
            self.assertEqual(token6.value, True)
            self.assertEqual(token6.offset, 32)

            token7 = lexer.get_next_token()
            self.assertEqual(token7.type, TokenType.EOF)

    def test_invalid_characters_throw_errors(self):
        # invalid character
        with StreamReader.from_string("my_var @ another_var") as reader1:
            lexer1 = Lexer(reader1)
            lexer1.get_next_token()
            
            with self.assertRaises(ValueError) as context1:
                lexer1.get_next_token()
            self.assertIn("Unexpected character '@'", str(context1.exception))

        # identifier starts with number
        with StreamReader.from_string("123badVar") as reader2:
            lexer2 = Lexer(reader2)
            with self.assertRaises(ValueError) as context2:
                lexer2.get_next_token()
            self.assertIn("Invalid numeric literal", str(context2.exception))
                
        # identifier starts with '_' 
        with StreamReader.from_string("_badVar") as reader3:
            lexer3 = Lexer(reader3)
            with self.assertRaises(ValueError) as context3:
                lexer3.get_next_token()
            self.assertIn("Unexpected character '_'", str(context3.exception))

    def test_operators_and_maximal_munch(self):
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

    def test_numbers(self):
        source_code = "0 123 3.14 0.005"
        with StreamReader.from_string(source_code) as reader:
            lexer = Lexer(reader)

            token1 = lexer.get_next_token()
            self.assertEqual(token1.type, TokenType.INT_LITERAL)
            self.assertEqual(token1.value, 0)

            t2 = lexer.get_next_token()
            self.assertEqual(t2.type, TokenType.INT_LITERAL)
            self.assertEqual(t2.value, 123)

            t3 = lexer.get_next_token()
            self.assertEqual(t3.type, TokenType.FLOAT_LITERAL)
            self.assertEqual(t3.value, 3.14)

            t4 = lexer.get_next_token()
            self.assertEqual(t4.type, TokenType.FLOAT_LITERAL)
            self.assertEqual(t4.value, 0.005)

    def test_strings_and_escapes(self):
        source_code = r'"hello" "line\nbreak" "esc\"quote"'
        with StreamReader.from_string(source_code) as reader:
            lexer = Lexer(reader)

            token1 = lexer.get_next_token()
            self.assertEqual(token1.type, TokenType.STRING_LITERAL)
            self.assertEqual(token1.value, "hello")

            token2 = lexer.get_next_token()
            self.assertEqual(token2.type, TokenType.STRING_LITERAL)
            self.assertEqual(token2.value, "line\nbreak") 

            token3 = lexer.get_next_token()
            self.assertEqual(token3.type, TokenType.STRING_LITERAL)
            self.assertEqual(token3.value, 'esc"quote') 

    def test_punctuation(self):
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

if __name__ == '__main__':
    unittest.main()