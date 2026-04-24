import io
import os

EMPTY = '\x00'
STX = '\x02'
ETX = '\x03'

class StreamReader:
    def __init__(self, stream: io.TextIOBase) -> None:
        """Initializes the stream reader with an open text stream."""
        self.stream = stream
        self.offset = 0
        self.line = 1
        self.column = 1

        self._peek_char: str = EMPTY
        self.current_char: str = STX

        self._current_char_byte_length = 0

        self.advance()

    @classmethod
    def from_file(cls, file_path: str) -> 'StreamReader':
        """Factory method to create a StreamReader directly from a file."""
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Source file not found: {file_path}")
        
        try:
            file_stream = open(file_path, 'r', encoding='utf-8')
        except OSError as e:
            raise ValueError(f"Fatal error: Cannot read source file '{file_path}'. OS says: {e}") from e
        
        try:
            return cls(file_stream)
        except Exception:
            file_stream.close()
            raise
    
    @classmethod
    def from_string(cls, text: str) -> 'StreamReader':
        """Factory method to create a Reader from a raw string."""
        string_stream = io.StringIO(text)
        return cls(string_stream)
    
    def _read_next_char(self) -> str:
        """Internal method to read exactly 1 character from the stream."""
        if self._peek_char != EMPTY:
            char = self._peek_char
            self._peek_char = EMPTY
            return char
        
        char = self.stream.read(1)
        return char if char != '' else ETX

    def advance(self) -> None:
        """Moves the pointer to the next character and precisely tracks lines, columns, and offsets."""
        
        if self.current_char == '\n':
            self.line += 1
            self.column = 0

        if self.current_char != ETX and self.current_char != STX:
            self.offset += self._current_char_byte_length
            self.column += 1
        
        char = self._read_next_char()
        
        # '\r' and '\r\n' is treated like '\n'
        if char == '\r':
            self.current_char = '\n'

            if self.peek() == '\n':
                self._read_next_char()
                self._current_char_byte_length = len('\r\n'.encode('utf-8'))
            else:
                self._current_char_byte_length = len('\r'.encode('utf-8'))
                
        elif char == ETX:
            self.current_char = ETX
            self._current_char_byte_length = 0
            
        else:
            self.current_char = char
            self._current_char_byte_length = len(char.encode('utf-8'))

    def peek(self) -> str:
        """Returns the next character without consuming it."""
        # If the buffer is empty, read 1 character ahead and freeze it in the buffer
        if self._peek_char is EMPTY:
            char = self.stream.read(1)
            self._peek_char = char if char != '' else ETX
            
        return self._peek_char

    def close(self) -> None:
        """Closes the underlying stream."""
        if not self.stream.closed:
            self.stream.close()

    def __enter__(self) -> 'StreamReader':
        """Enables the use of the 'with' statement."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """Automatically closes the stream when exiting the 'with' block, even if an error occurs."""
        self.close()

    def __del__(self) -> None:
        self.close()
        