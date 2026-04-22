from tokens import Token, TokenType, KEYWORDS, TYPE_KEYWORDS, BOOL_LITERALS, PUNCTUATION, OPERATORS
from stream_reader import StreamReader
from config import InterpreterConfig


class Lexer:
    def __init__(self, reader: StreamReader, config: InterpreterConfig = InterpreterConfig()) -> None:
        self.reader = reader
        self.config = config

    def get_next_token(self) -> Token:
        """Reads the source code character by character and produces the next available Token."""
        self._skip_whitespace()

        # FREEZE THE STARTING POSITION FOR THE TOKEN
        start_offset = self.reader.offset
        start_line = self.reader.line
        start_col = self.reader.column

        # comment
        comment_token = self._try_read_comment(start_line, start_col, start_offset)
        if comment_token:
            return comment_token
            
        # special '$' identifier
        dollar_token = self._try_read_dollar_identifier(start_line, start_col, start_offset)
        if dollar_token:
            return dollar_token
            
        # variables and keywords (must start with a letter)
        identifier_token = self._try_read_identifier(start_line, start_col, start_offset)
        if identifier_token:
            return identifier_token
        
        # operators
        operator_token = self._try_read_operator(start_line, start_col, start_offset)
        if operator_token:
            return operator_token

        # punctuation
        punctuation_token = self._try_read_punctuation(start_line, start_col, start_offset)
        if punctuation_token:
            return punctuation_token

        number_token = self._try_read_number(start_line, start_col, start_offset)
        if number_token:
            return number_token

        # strings
        if self.reader.current_char == '"':
            return self._read_string(start_line, start_col, start_offset)

        # error handling
        char = self.reader.current_char
        self.reader.advance()
        raise ValueError(f"[Lexical Error] Line {start_line}, Column {start_col}: Unexpected character '{char}'.")
        
        return Token(TokenType.EOF, None, self.reader.line, self.reader.column, self.reader.offset)

    def _skip_whitespace(self) -> None:
        """Consumes all consecutive spaces, tabs, and newlines."""
        while self.reader.current_char.isspace():
            self.reader.advance()

    def _try_read_comment(self, start_line: int, start_col: int, start_offset: int) -> Token | None:
        """Attempts to read a comment. Returns a COMMENT Token if successful, or None if the current character is not '#'."""
        if self.reader.current_char != '#':
            return None
        
        # skip '#' character
        self.reader.advance()
        value_chars = []

        while self.reader.current_char != '\n':
            value_chars.append(self.reader.current_char)
            self.reader.advance()
            
        value_str = "".join(value_chars)
        return Token(TokenType.COMMENT, value_str, start_line, start_col, start_offset)

    def _try_read_dollar_identifier(self, start_line: int, start_col: int, start_offset: int) -> Token | None:
        """Attempts to read the special reference identifier '$'."""
        if self.reader.current_char == '$':
            self.reader.advance()
            return Token(TokenType.IDENTIFIER, "$", start_line, start_col, start_offset)
        return None

    def _try_read_identifier(self, start_line: int, start_col: int, start_offset: int) -> Token | None:
        """Attempts to read an identifier or keyword. Returns None if it doesn't start with a letter."""
        if not self.reader.current_char.isalpha():
            return None
        
        value_chars = []
        
        while self._is_id_char(self.reader.current_char):
            if len(value_chars) == self.config.max_identifier_length:
                raise ValueError(f"[Lexical Error] Line {start_line}, Column {start_col}: Identifier exceeds maximum length of 255 characters.")
            
            value_chars.append(self.reader.current_char)
            self.reader.advance()
            
        value_str = "".join(value_chars)
        token_type = KEYWORDS.get(value_str) or TYPE_KEYWORDS.get(value_str) or BOOL_LITERALS.get(value_str) or TokenType.IDENTIFIER

        return Token(token_type, value_str, start_line, start_col, start_offset)

    def _is_id_char(self, char: str) -> bool:
        """Checks if a character is a valid part of an identifier (letter, digit, or underscore)."""
        return char.isalnum() or char == '_'

    def _try_read_operator(self, start_line: int, start_col: int, start_offset: int) -> Token | None:
        char = self.reader.current_char
        single_type, double_type = OPERATORS.get(char, (None, None))

        if not single_type:
            return None
        
        self.reader.advance()
        if double_type and self.reader.current_char == '=':
            self.reader.advance()
            return Token(double_type, char + "=", start_line, start_col, start_offset)
        
        return Token(single_type, char, start_line, start_col, start_offset)

    def _try_read_punctuation(self, start_line: int, start_col: int, start_offset: int) -> Token | None:
        char = self.reader.current_char
        token_type = PUNCTUATION.get(char)
        if not token_type:
            return None
        
        self.reader.advance()
        return Token(token_type, char, start_line, start_col)

    def _try_read_number(self, start_line: int, start_col: int, start_offset: int) -> Token | None:
        """Consumes digits (and optionally a decimal point) to produce an Integer or Float literal token."""
        if not self.reader.current_char.isdecimal():
            return None

        int_part = self._read_integer_part(start_line, start_col, start_offset)

        # float check
        if self.reader.current_char == '.':
            if self.reader.peek().isdecimal():
                self.reader.advance()

                frac_part = self._read_fractional_part(start_line, start_col, start_offset)
                final_value = int_part + frac_part

                return Token(TokenType.FLOAT_LITERAL, final_value, start_line, start_col, start_offset)

        return Token(TokenType.INT_LITERAL, int_part, start_line, start_col, start_offset)
    
    def _read_integer_part(self, start_line: int, start_col: int, start_offset: int) -> int:
        """Reads the integer part of a number, protecting against leading zeros and overflow."""
        value = 0

        if self.reader.current_char == '0':
            self.reader.advance()
            if self.reader.current_char.isdecimal():
                raise ValueError(f"[Lexical Error] Line {start_line}, Column {start_col}: Invalid numeric literal. Numbers cannot have leading zeros.")
            return 0
        
        while self.reader.current_char.isdecimal():
            digit = ord(self.reader.current_char) - ord('0')

            if value > (self.config.max_int_value - digit) // 10:
                raise ValueError(f"[Lexical Error] Line {start_line}, Column {start_col}: Integer literal exceeds maximum allowed value.")

            value = value * 10 + digit
            self.reader.advance()
            
        return value
    
    def _read_string(self, start_line: int, start_col: int, start_offset: int) -> Token:
        """Consumes characters inside quotes to produce a string literal token, handling escape sequences."""
        self.reader.advance() # skip the opening quote '"'
        value = ""
        
        escape_map = {'n': '\n', 't': '\t', '"': '"', '\\': '\\'}

        while self.reader.current_char is not None and self.reader.current_char != '"':
            char = self.reader.current_char

            # multi-line strings are not allowed
            if char == '\n':
                raise ValueError(f"[Lexical Error] Line {start_line}, Column {start_col}: Unterminated string. Strings cannot span multiple lines.")
            
            if char == '\\':
                self.reader.advance()
                escaped_char = self.reader.current_char
                
                if escaped_char is None:
                    break
                    
                value += escape_map.get(escaped_char, "\\" + escaped_char)
            else:
                value += char
                
            self.reader.advance()
            
        if self.reader.current_char is None:
            raise ValueError(f"[Lexical Error] Line {start_line}, Column {start_col}: Unterminated string at end of file.")
            
        self.reader.advance() # skip the closing quote '"'
        return Token(TokenType.STRING_LITERAL, value, start_line, start_col, start_offset)
