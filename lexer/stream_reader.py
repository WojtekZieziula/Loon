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
        