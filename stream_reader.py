class StreamReader:
    def __init__(self, source_code: str) -> None:
        self.source_code = source_code
        self.offset = 0
        self.line = 1
        self.column = 1
        self.current_char = self.source_code[self.offset] if len(self.source_code) > 0 else None

    def advance(self) -> None:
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

    def peek(self) -> str | None:
        """Returns the next character without consuming it, or None if the end of the file is reached."""
        peek_offset = self.offset + 1
        if peek_offset > len(self.source_code) - 1:
            return None
        return self.source_code[peek_offset]
