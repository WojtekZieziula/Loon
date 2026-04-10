from tokens import Token, TokenType, KEYWORDS, TYPE_KEYWORDS, BOOL_KEYWORDS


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
    def __init__(self, source_code: str) -> None:
        self.source_code = source_code
        self.offset = 0
        self.line = 1
        self.column = 1
        self.current_char = self.source_code[self.offset] if len(self.source_code) > 0 else None

    def get_next_token(self) -> Token:
        """Reads the source code character by character and produces the next available Token."""
        while self.current_char is not None:
            
            # skip whitespace
            if self.current_char.isspace():
                self._skip_whitespace()
                continue

            # skip comments
            if self.current_char == '#':
                self._skip_comment()
                continue
                
            # FREEZE THE STARTING POSITION FOR THE TOKEN
            start_offset = self.offset
            start_line = self.line
            start_col = self.column
            
            # special '$' identifier
            if self.current_char == '$':
                self._advance()
                return Token(TokenType.IDENTIFIER, "$", start_line, start_col, start_offset)
                
            # variables and keywords (must start with a letter)
            if self.current_char.isalpha():
                return self._read_identifier(start_line, start_col, start_offset)

            # operators
            if self.current_char in OPERATORS:
                char = self.current_char
                single_type, double_type = OPERATORS[char]
                self._advance()
                
                if self.current_char == '=':
                    self._advance()
                    return Token(double_type, char + "=", start_line, start_col, start_offset)
                
                return Token(single_type, char, start_line, start_col, start_offset)

            # punctuation
            if self.current_char in PUNCTUATION:
                char = self.current_char
                token_type = PUNCTUATION[char]
                self._advance()
                return Token(token_type, char, start_line, start_col, start_offset)

            # numbers
            if self.current_char.isdigit():
                return self._read_number(start_line, start_col, start_offset)

            # strings
            if self.current_char == '"':
                return self._read_string(start_line, start_col, start_offset)

            # error handling
            char = self.current_char
            self._advance()
            raise ValueError(f"[Lexical Error] Line {start_line}, Column {start_col}: Unexpected character '{char}'.")
        
        return Token(TokenType.EOF, None, self.line, self.column, self.offset)

    def _advance(self) -> None:
        """Moves the pointer to the next character and precisely tracks lines and columns."""
        if self.current_char == '\n':
            self.line += 1
            self.column = 0

        self.offset += 1
        if self.offset > len(self.source_code) - 1:
            self.current_char = None
        else:
            self.current_char = self.source_code[self.offset]
            self.column += 1

    def _peek(self) -> str | None:
        """Returns the next character without consuming it, or None if the end of the file is reached."""
        peek_offset = self.offset + 1
        if peek_offset > len(self.source_code) - 1:
            return None
        return self.source_code[peek_offset]

    def _skip_whitespace(self) -> None:
        """Consumes all consecutive spaces, tabs, and newlines."""
        while self.current_char is not None and self.current_char.isspace():
            self._advance()

    def _skip_comment(self) -> None:
        """Consumes everything after the '#' symbol until the end of the line."""
        while self.current_char is not None and self.current_char != '\n':
            self._advance()

    def _read_identifier(self, start_line: int, start_col: int, start_offset: int) -> Token:
        """Consumes a sequence of alphanumeric characters or underscores to form an identifier or keyword."""
        value = ""
        # as long as it is a letter, digit, or underscore
        while self.current_char is not None and (self.current_char.isalnum() or self.current_char == '_'):
            value += self.current_char
            self._advance()
            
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

    def _consume_digits(self) -> str:
        """Consumes consecutive digits and returns them as a single string."""
        digits = ""
        while self.current_char is not None and self.current_char.isdigit():
            digits += self.current_char
            self._advance()
        return digits

    def _read_number(self, start_line: int, start_col: int, start_offset: int) -> Token:
        """Consumes digits (and optionally a decimal point) to produce an Integer or Float literal token."""
        # consuming the first batch of digits
        value_str = self._consume_digits()
        
        # float check
        if self.current_char == '.' and (self._peek() and self._peek().isdigit()):
            self._advance()          # consume the dot
            value_str += "." + self._consume_digits()
            is_float = True
        else:
            is_float = False

        # detects invalid identifiers, like 123var
        if self.current_char is not None and (self.current_char.isalpha() or self.current_char == '_'):
            raise ValueError(f"[Lexical Error] Line {start_line}, Column {start_col}: Invalid numeric literal or identifier starting with a digit.")

        if is_float:
            return Token(TokenType.FLOAT_LITERAL, float(value_str), start_line, start_col, start_offset)
        return Token(TokenType.INT_LITERAL, int(value_str), start_line, start_col, start_offset)

    def _read_string(self, start_line: int, start_col: int, start_offset: int) -> Token:
            """Consumes characters inside quotes to produce a string literal token, handling escape sequences."""
            self._advance() # skip the opening quote '"'
            value = ""
            
            while self.current_char is not None and self.current_char != '"':
                # multi-line strings are not allowed
                if self.current_char == '\n':
                    raise ValueError(f"[Lexical Error] Line {start_line}, Column {start_col}: Unterminated string. Strings cannot span multiple lines.")
                
                if self.current_char == '\\':                           # escape characters handling
                    self._advance()                                      # skip the '\'
                    
                    if self.current_char is None:
                        break
                        
                    if self.current_char == 'n': value += '\n'
                    elif self.current_char == 't': value += '\t'
                    elif self.current_char == '"': value += '"'
                    elif self.current_char == '\\': value += '\\'
                    else: value += "\\" + self.current_char             # unknown escape character
                else:
                    value += self.current_char
                    
                self._advance()
                
            if self.current_char is None:
                raise ValueError(f"[Lexical Error] Line {start_line}, Column {start_col}: Unterminated string at end of file.")
                
            self._advance() # skip the closing quote '"'
            return Token(TokenType.STRING_LITERAL, value, start_line, start_col, start_offset)

    
