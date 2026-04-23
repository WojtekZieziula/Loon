from tokens import Token, TokenType, KEYWORDS, TYPE_KEYWORDS, BOOL_LITERALS, BOOL_VALUES, PUNCTUATION, OPERATORS
from stream_reader import StreamReader, ETX
from config import InterpreterConfig


class Lexer:
    def __init__(self, reader: StreamReader, config: InterpreterConfig = InterpreterConfig()) -> None:
        self.reader = reader
        self.config = config

    def get_next_token(self) -> Token:
        """Reads the source code character by character and produces the next available Token."""
        self._skip_whitespace()

        start_offset = self.reader.offset
        start_line = self.reader.line
        start_col = self.reader.column

        parsers = (
            self._try_read_comment,
            self._try_read_dollar_identifier,
            self._try_read_identifier,
            self._try_read_operator,
            self._try_read_punctuation,
            self._try_read_number,
            self._try_read_string,
            self._try_read_eof
        )

        for parser in parsers:
            token = parser(start_line, start_col, start_offset)
            if token:
                return token
            
        char = self.reader.current_char
        raise ValueError(f"[Lexical Error] Line {start_line}, Column {start_col}: Unexpected character '{char}'.")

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

        while self.reader.current_char != '\n' and self.reader.current_char != ETX:
            if len(value_chars) == self.config.max_comment_length:
                raise ValueError(f"[Lexical Error] Line {self.reader.line}, Column {self.reader.column}: Comment exceeds maximum length of {self.config.max_comment_length} characters.")
            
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
                raise ValueError(f"[Lexical Error] Line {self.reader.line}, Column {self.reader.column}: Identifier exceeds maximum length of {self.config.max_identifier_length} characters.")
            
            value_chars.append(self.reader.current_char)
            self.reader.advance()
            
        value_str = "".join(value_chars)
        token_type = KEYWORDS.get(value_str) or TYPE_KEYWORDS.get(value_str) or BOOL_LITERALS.get(value_str) or TokenType.IDENTIFIER
        value = BOOL_VALUES.get(value_str, value_str)

        return Token(token_type, value, start_line, start_col, start_offset)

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
        return Token(token_type, char, start_line, start_col, start_offset)

    def _try_read_number(self, start_line: int, start_col: int, start_offset: int) -> Token | None:
        """Consumes digits (and optionally a decimal point) to produce an Integer or Float literal token."""
        if not self.reader.current_char.isdecimal():
            return None

        int_part, int_digits_used = self._read_integer_part(start_line, start_col, start_offset)

        # float check
        if self.reader.current_char == '.':
            if self.reader.peek().isdecimal():
                self.reader.advance()

                frac_part = self._read_fractional_part(start_line, start_col, start_offset, int_digits_used)
                final_value = int_part + frac_part

                return Token(TokenType.FLOAT_LITERAL, final_value, start_line, start_col, start_offset)

        return Token(TokenType.INT_LITERAL, int_part, start_line, start_col, start_offset)
    
    def _read_integer_part(self, start_line: int, start_col: int, start_offset: int) -> tuple[int, int]:
        """Reads the integer part, returning a tuple: (value, number_of_significant_digits_used)."""
        value = 0
        digits_used = 0

        if self.reader.current_char == '0':
            self.reader.advance()
            if self.reader.current_char.isdecimal():
                raise ValueError(f"[Lexical Error] Line {start_line}, Column {start_col}: Invalid numeric literal. Numbers cannot have leading zeros.")
        else:
            while self.reader.current_char.isdecimal():
                digit = ord(self.reader.current_char) - ord('0')

                if value > (self.config.max_int_value - digit) // 10:
                    raise ValueError(f"[Lexical Error] Line {start_line}, Column {start_col}: Integer literal exceeds maximum allowed value.")

                value = value * 10 + digit
                digits_used += 1
                self.reader.advance()
            
        return value, digits_used
    
    def _read_fractional_part(self, start_line: int, start_col: int, start_offset: int, int_digits_used: int) -> float:
        """Reads the fractional part of a number, respecting the total significant digits limit."""
        frac_part = 0
        frac_count = 0
        
        remaining_digits = self.config.max_significant_digits - int_digits_used

        if remaining_digits <= 0:
            raise ValueError(f"[Lexical Error] Line {start_line}, Column {start_col}: Floating point literal exceeds maximum precision of {self.config.max_significant_digits} significant digits.")

        while self.reader.current_char.isdecimal():
            digit = ord(self.reader.current_char) - ord('0')
            
            if frac_count >= remaining_digits:
                raise ValueError(f"[Lexical Error] Line {start_line}, Column {start_col}: Floating point literal exceeds maximum precision of {self.config.max_significant_digits} significant digits.")
                
            frac_part = frac_part * 10 + digit
            frac_count += 1
            self.reader.advance()
            
        return frac_part / (10 ** frac_count)

    def _try_read_string(self, start_line: int, start_col: int, start_offset: int) -> Token | None:
        """Consumes characters inside quotes to produce a string literal token, handling escape sequences."""
        if self.reader.current_char != '"':
            return None
        
        self.reader.advance() # skip the opening quote '"'
        value_chars = []

        escape_map = {'n': '\n', 't': '\t', '"': '"', '\\': '\\'}

        while self.reader.current_char != ETX and self.reader.current_char != '"':
            if len(value_chars) >= self.config.max_string_length:
                raise ValueError(f"[Lexical Error] Line {start_line}, Column {start_col}: String literal exceeds maximum length of {self.config.max_string_length} characters.")

            char = self.reader.current_char

            if char == '\n':
                raise ValueError(f"[Lexical Error] Line {start_line}, Column {start_col}: Unterminated string. Strings cannot span multiple lines.")
            
            if char == '\\':
                self.reader.advance()
                escaped_char = self.reader.current_char
                
                if escaped_char == ETX:
                    raise ValueError(f"[Lexical Error] Line {start_line}, Column {start_col}: Unterminated string at end of file after escape character.")
                
                if escaped_char in escape_map:
                    value_chars.append(escape_map[escaped_char])
                else:
                    raise ValueError(f"[Lexical Error] Line {self.reader.line}, Column {self.reader.column}: Invalid escape sequence '\\{escaped_char}'.")
            else:
                value_chars.append(char)
                
            self.reader.advance()
            
        if self.reader.current_char == ETX:
            raise ValueError(f"[Lexical Error] Line {start_line}, Column {start_col}: Unterminated string at end of file.")
            
        self.reader.advance() # skip the closing quote '"'
        
        final_value = "".join(value_chars)
        
        return Token(TokenType.STRING_LITERAL, final_value, start_line, start_col, start_offset)

    def _try_read_eof(self, start_line: int, start_col: int, start_offset: int) -> Token | None:
        """Checks for the End Of File character (ETX) and returns an EOF token."""
        if self.reader.current_char == ETX:
            return Token(TokenType.EOF, "", start_line, start_col, start_offset)
        return None
    