import io
import os

class StreamReader:
    def __init__(self, stream: io.TextIOBase) -> None:
        """Initializes the stream reader with an open text stream."""
        self.stream = stream
        self.offset = 0
        self.line = 1
        self.column = 1

        # buffer for peeking the next character
        self._peek_char = None

        # read first char
        self.current_char = self._read_next_char()

        # remove optional BOM if present
        if self.current_char == '\ufeff':
            self.current_char = self._read_next_char()

    @classmethod
    def from_file(cls, file_path: str) -> 'StreamReader':
        """Factory method to create a StreamReader directly from a file."""
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Source file not found: {file_path}")
        
        file_stream = open(file_path, 'r', encoding='utf-8')
        return cls(file_stream)
    
    @classmethod
    def from_string(cls, text: str) -> 'StreamReader':
        """Factory method to create a Reader from a raw string."""
        normalized_text = text.replace('\r\n', '\n')
        string_stream = io.StringIO(normalized_text)
        return cls(string_stream)
    
    def _read_next_char(self) -> str | None:
        """Internal method to read exactly 1 character from the stream."""
        if self._peek_char is not None:
            char = self._peek_char
            self._peek_char = None
            return char
        
        char = self.stream.read(1)
        return char if char != '' else None

    def advance(self) -> None:
        """Moves the pointer to the next character and precisely tracks lines, columns, and offsets."""
        if self.current_char == '\n':
            self.line += 1
            self.column = 0

        self.offset += 1
        self.current_char = self._read_next_char()
        
        if self.current_char is not None:
            self.column += 1

    def peek(self) -> str | None:
        """Returns the next character without consuming it."""
        # If the buffer is empty, read 1 character ahead and freeze it in the buffer
        if self._peek_char is None:
            char = self.stream.read(1)
            self._peek_char = char if char != '' else None
            
        return self._peek_char
        
    def close(self) -> None:
        """Closes the underlying stream."""
        self.stream.close()

    def __enter__(self) -> 'StreamReader':
        """Enables the use of the 'with' statement."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """Automatically closes the stream when exiting the 'with' block, even if an error occurs."""
        self.close()
        