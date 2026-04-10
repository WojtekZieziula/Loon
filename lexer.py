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
    def __init__(self, source_code: str):
        self.source_code = source_code
        self.offset = 0
        self.line = 1
        self.column = 1
        self.current_char = self.source_code[self.offset] if len(self.source_code) > 0 else None

    def advance(self):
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

    def peek(self):
        """Peeks at the next character without consuming it."""
        peek_offset = self.offset + 1
        if peek_offset > len(self.source_code) - 1:
            return None
        return self.source_code[peek_offset]

    def skip_whitespace(self):
        """Consumes all spaces, tabs and newlines."""
        while self.current_char is not None and self.current_char.isspace():
            self.advance()

    def skip_comment(self):
        """Consumes everything after the '#' symbol until the end of the line."""
        while self.current_char is not None and self.current_char != '\n':
            self.advance()

    def _read_identifier(self, start_line, start_col, start_offset) -> Token:
        """Private helper method to read full words (variable names and keywords)."""
        value = ""
        # As long as it is a letter, digit, or underscore
        while self.current_char is not None and (self.current_char.isalnum() or self.current_char == '_'):
            value += self.current_char
            self.advance()
            
        # Quick lookup in Sets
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
            self.advance()
        return digits

    def _read_number(self, start_line, start_col, start_offset) -> Token:
        # consuming the first batch of digits
        value_str = self._consume_digits()
        
        # float check
        if self.current_char == '.' and (self.peek() and self.peek().isdigit()):
            self.advance()          # consume the dot
            value_str += "." + self._consume_digits()
            return Token(TokenType.FLOAT_LITERAL, float(value_str), start_line, start_col, start_offset)

        return Token(TokenType.INT_LITERAL, int(value_str), start_line, start_col, start_offset)

    def _read_string(self, start_line, start_col, start_offset) -> Token:
            self.advance() # skip the opening quote '"'
            value = ""
            
            while self.current_char is not None and self.current_char != '"':
                # multi-line strings are not allowed
                if self.current_char == '\n':
                    raise ValueError(f"[Lexical Error] Line {start_line}, Column {start_col}: Unterminated string. Strings cannot span multiple lines.")
                
                if self.current_char == '\\':                           # escape characters handling
                    self.advance()                                      # skip the '\'
                    
                    if self.current_char is None:
                        break
                        
                    if self.current_char == 'n': value += '\n'
                    elif self.current_char == 't': value += '\t'
                    elif self.current_char == '"': value += '"'
                    elif self.current_char == '\\': value += '\\'
                    else: value += "\\" + self.current_char             # unknown escape character
                else:
                    value += self.current_char
                    
                self.advance()
                
            if self.current_char is None:
                raise ValueError(f"[Lexical Error] Line {start_line}, Column {start_col}: Unterminated string at end of file.")
                
            self.advance() # skip the closing quote '"'
            return Token(TokenType.STRING_LITERAL, value, start_line, start_col, start_offset)

    def get_next_token(self) -> Token:
        """The main State Machine of the Lexer."""
        while self.current_char is not None:
            
            # skip whitespace
            if self.current_char.isspace():
                self.skip_whitespace()
                continue

            # skip comments
            if self.current_char == '#':
                self.skip_comment()
                continue
                
            # FREEZE THE STARTING POSITION FOR THE TOKEN
            start_offset = self.offset
            start_line = self.line
            start_col = self.column
            
            # special '$' identifier
            if self.current_char == '$':
                self.advance()
                return Token(TokenType.IDENTIFIER, "$", start_line, start_col, start_offset)
                
            # variables and keywords (must start with a letter)
            if self.current_char.isalpha():
                return self._read_identifier(start_line, start_col, start_offset)

            # operators
            if self.current_char in OPERATORS:
                char = self.current_char
                single_type, double_type = OPERATORS[char]
                self.advance()
                
                if self.current_char == '=':
                    self.advance()
                    return Token(double_type, char + "=", start_line, start_col, start_offset)
                
                return Token(single_type, char, start_line, start_col, start_offset)

            # punctuation
            if self.current_char in PUNCTUATION:
                char = self.current_char
                token_type = PUNCTUATION[char]
                self.advance()
                return Token(token_type, char, start_line, start_col, start_offset)

            # numbers
            if self.current_char.isdigit():
                return self._read_number(start_line, start_col, start_offset)

            # strings
            if self.current_char == '"':
                return self._read_string(start_line, start_col, start_offset)

            # error handling
            char = self.current_char
            self.advance()
            raise ValueError(f"[Lexical Error] Line {start_line}, Column {start_col}: Unexpected character '{char}'.")
        
        return Token(TokenType.EOF, None, self.line, self.column, self.offset)
