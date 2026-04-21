from tokens import Token, TokenType, KEYWORDS, TYPE_KEYWORDS, BOOL_KEYWORDS
from stream_reader import StreamReader


PUNCTUATION = {
    '(': TokenType.LPAREN, ')': TokenType.RPAREN,
    '{': TokenType.LBRACE, '}': TokenType.RBRACE,
    ',': TokenType.COMMA,  ';': TokenType.SEMICOLON,
    '.': TokenType.DOT
}

OPERATORS = {
    '+': (TokenType.PLUS, TokenType.PLUS_ASSIGN),
    '-': (TokenType.MINUS, TokenType.MINUS_ASSIGN),
    '*': (TokenType.MUL, TokenType.MUL_ASSIGN),
    '/': (TokenType.DIV, TokenType.DIV_ASSIGN),
    '=': (TokenType.ASSIGN, TokenType.EQ),
    '<': (TokenType.LESS, TokenType.LESS_EQ),
    '>': (TokenType.GREATER, TokenType.GREATER_EQ),
    '!': (TokenType.NOT, TokenType.NEQ)
}


class Lexer:
    def __init__(self, reader: StreamReader) -> None:
        self.reader = reader

    def get_next_token(self) -> Token:
        """Reads the source code character by character and produces the next available Token."""
        while self.reader.current_char is not None:
            
            # skip whitespace
            if self.reader.current_char.isspace():
                self._skip_whitespace()
                continue

            # skip comments
            if self.reader.current_char == '#':
                self._skip_comment()
                continue
                
            # FREEZE THE STARTING POSITION FOR THE TOKEN
            start_offset = self.reader.offset
            start_line = self.reader.line
            start_col = self.reader.column
            
            # special '$' identifier
            if self.reader.current_char == '$':
                self.reader.advance()
                return Token(TokenType.IDENTIFIER, "$", start_line, start_col, start_offset)
                
            # variables and keywords (must start with a letter)
            if self.reader.current_char.isalpha():
                return self._read_identifier(start_line, start_col, start_offset)

            # operators
            if self.reader.current_char in OPERATORS:
                char = self.reader.current_char
                single_type, double_type = OPERATORS[char]
                self.reader.advance()
                
                if self.reader.current_char == '=':
                    self.reader.advance()
                    return Token(double_type, char + "=", start_line, start_col, start_offset)
                
                return Token(single_type, char, start_line, start_col, start_offset)

            # punctuation
            if self.reader.current_char in PUNCTUATION:
                char = self.reader.current_char
                token_type = PUNCTUATION[char]
                self.reader.advance()
                return Token(token_type, char, start_line, start_col, start_offset)

            # numbers
            if self.reader.current_char.isdigit():
                return self._read_number(start_line, start_col, start_offset)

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
        while self.reader.current_char is not None and self.reader.current_char.isspace():
            self.reader.advance()

    def _skip_comment(self) -> None:
        """Consumes everything after the '#' symbol until the end of the line."""
        while self.reader.current_char is not None and self.reader.current_char != '\n':
            self.reader.advance()

    def _read_identifier(self, start_line: int, start_col: int, start_offset: int) -> Token:
        """Consumes a sequence of alphanumeric characters or underscores to form an identifier or keyword."""
        value = ""
        
        while len(value) < 255 and self._is_id_char(self.reader.current_char):
            value += self.reader.current_char
            self.reader.advance()
        
        if self._skip_excess_identifier_chars():
            raise ValueError(f"[Lexical Error] Line {start_line}, Column {start_col}: Identifier exceeds maximum length of 255 characters.")

        # quick lookup in Sets
        if value in KEYWORDS:
            return Token(TokenType.KEYWORD, value, start_line, start_col, start_offset)
        elif value in TYPE_KEYWORDS:
            return Token(TokenType.TYPE_KEYWORD, value, start_line, start_col, start_offset)
        elif value in BOOL_KEYWORDS:
            python_bool = True if value == "true" else False
            return Token(TokenType.BOOL_LITERAL, python_bool, start_line, start_col, start_offset)
        else:
            return Token(TokenType.IDENTIFIER, value, start_line, start_col, start_offset)

    def _is_id_char(self, char: str | None) -> bool:
        """Checks if a character is a valid part of an identifier (letter, digit, or underscore)."""
        return char is not None and (char.isalnum() or char == '_')

    def _skip_excess_identifier_chars(self) -> bool:
        """
        Consumes leftover identifier characters after the length limit is reached.
        Returns True if any excess characters were actually skipped.
        """
        excess_found = False
        while self._is_id_char(self.reader.current_char):
            excess_found = True
            self.reader.advance()
        return excess_found

    def _read_number(self, start_line: int, start_col: int, start_offset: int) -> Token:
        """Consumes digits (and optionally a decimal point) to produce an Integer or Float literal token."""
        # consuming the first batch of digits
        value_str = self._consume_digits()
        
        if len(value_str) > 1 and value_str.startswith('0'):
            raise ValueError(f"[Lexical Error] Line {start_line}, Column {start_col}: Invalid numeric literal. Numbers cannot have leading zeros.")
        
        # by default we assume our number is integer
        token_type = TokenType.INT_LITERAL

        if self.reader.current_char == '.':
            peek_char = self.reader.peek()
            if peek_char is not None and peek_char.isdigit():
                self.reader.advance()          # consume the dot
                value_str += "." + self._consume_digits()
                token_type = TokenType.FLOAT_LITERAL

        if self._is_id_char(self.reader.current_char):
            while self._is_id_char(self.reader.current_char):
                self.reader.advance()
                
            raise ValueError(f"[Lexical Error] Line {start_line}, Column {start_col}: Invalid numeric literal or identifier starting with a digit.")
            
        parsed_value = float(value_str) if token_type == TokenType.FLOAT_LITERAL else int(value_str)
        return Token(token_type, parsed_value, start_line, start_col, start_offset)
    
    def _consume_digits(self) -> str:
        """Consumes consecutive digits and returns them as a single string."""
        digits = ""
        while self.reader.current_char is not None and self.reader.current_char.isdigit():
            digits += self.reader.current_char
            self.reader.advance()
        return digits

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
