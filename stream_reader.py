import os


class StreamReader:
    def __init__(self, raw_content: str) -> None:
        """
        Initializes the stream reader with raw source code.
        Automatically handles UTF-8 BOM and normalizes line endings.
        """
        # remove optional BOM if present
        if raw_content.startswith('\ufeff'):
            raw_content = raw_content[1:]

        # convert windows CRLF
        self.source_code = raw_content.replace('\r\n', '\n')

        self.offset = 0
        self.line = 1
        self.column = 1
        self.current_char = self.source_code[self.offset] if len(self.source_code) > 0 else None

    @classmethod
    def from_file(cls, file_path: str) -> 'StreamReader':
        """
        Factory method to create a StreamReader directly from a file.
        Strictly enforces UTF-8 encoding.
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Source file not found: {file_path}")
        
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        return cls(content)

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
