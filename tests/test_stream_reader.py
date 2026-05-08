import unittest
import os
import tempfile
from lexer.stream_reader import StreamReader, ETX

class TestStreamReader(unittest.TestCase):
    
    def assert_reader_state(self, reader: StreamReader, expected_char: str, expected_line: int,
                            expected_col: int, expected_offset: int):
        self.assertEqual(
            reader.current_char, expected_char, 
            f"Expected char {repr(expected_char)}, got {repr(reader.current_char)} at Offset {reader.offset}"
        )
        self.assertEqual(
            reader.line, expected_line, 
            f"Expected line {expected_line}, got {reader.line}"
        )
        self.assertEqual(
            reader.column, expected_col, 
            f"Expected column {expected_col}, got {reader.column}"
        )
        self.assertEqual(
            reader.offset, expected_offset, 
            f"Expected offset {expected_offset}, got {reader.offset}"
        )

    def test_basic_character_iteration(self):
        with StreamReader.from_string("abc") as reader:
            self.assert_reader_state(reader, 'a', 1, 1, 0)
            
            reader.advance()
            self.assert_reader_state(reader, 'b', 1, 2, 1)
            
            reader.advance()
            self.assert_reader_state(reader, 'c', 1, 3, 2)

    def test_empty_string(self):
        with StreamReader.from_string("") as reader:
            self.assert_reader_state(reader, ETX, 1, 1, 0)

            reader.advance()
            self.assert_reader_state(reader, ETX, 1, 1, 0)

    def test_eof_handling(self):
        with StreamReader.from_string("a") as reader:
            self.assert_reader_state(reader, 'a', 1, 1, 0)
            
            reader.advance()
            self.assert_reader_state(reader, ETX, 1, 2, 1)
            
            reader.advance()
            self.assert_reader_state(reader, ETX, 1, 2, 1)

    def test_newline_variations_handling(self):
        with StreamReader.from_string("\r\na\r\n\rb\n\rc") as reader:
            self.assert_reader_state(reader, '\n', 1, 1, 0)

            reader.advance()
            self.assert_reader_state(reader, 'a', 2, 1, 2)

            reader.advance()
            self.assert_reader_state(reader, '\n', 2, 2, 3)

            reader.advance()
            self.assert_reader_state(reader, '\n', 3, 1, 5)

            reader.advance()
            self.assert_reader_state(reader, 'b', 4, 1, 6)

            reader.advance()
            self.assert_reader_state(reader, '\n', 4, 2, 7)

            reader.advance()
            self.assert_reader_state(reader, '\n', 5, 1, 8)

            reader.advance()
            self.assert_reader_state(reader, 'c', 6, 1, 9)

            reader.advance()
            self.assert_reader_state(reader, ETX, 6, 2, 10)

    def test_carriage_return_at_eof(self):
        with StreamReader.from_string("a\r") as reader:
            self.assert_reader_state(reader, 'a', 1, 1, 0)
            
            reader.advance()
            self.assert_reader_state(reader, '\n', 1, 2, 1)
            
            reader.advance()
            self.assert_reader_state(reader, ETX, 2, 1, 2)

    def test_multi_byte_character_offsets(self):
        """Tests if offset is accurately tracked for multi-byte UTF-8 characters."""
        with StreamReader.from_string("aą🀅b") as reader:
            self.assert_reader_state(reader, 'a', 1, 1, 0)
            
            reader.advance()
            self.assert_reader_state(reader, 'ą', 1, 2, 1)

            reader.advance()
            self.assert_reader_state(reader, '🀅', 1, 3, 3)

            reader.advance()
            self.assert_reader_state(reader, 'b', 1, 4, 7)

            reader.advance()
            self.assert_reader_state(reader, ETX, 1, 5, 8)

    def test_peek(self):
        with StreamReader.from_string("ąbcć") as reader:
            self.assert_reader_state(reader, 'ą', 1, 1, 0)

            for _ in range(10):
                self.assertEqual(reader.peek(), 'b')

            self.assert_reader_state(reader, 'ą', 1, 1, 0)

            reader.advance()
            self.assert_reader_state(reader, 'b', 1, 2, 2)

    def test_peek_at_eof(self):
        with StreamReader.from_string("z") as reader:
            self.assert_reader_state(reader, 'z', 1, 1, 0)
            
            reader.advance()
            self.assert_reader_state(reader, ETX, 1, 2, 1)
            
            self.assertEqual(reader.peek(), ETX)
            
            reader.advance()
            self.assert_reader_state(reader, ETX, 1, 2, 1)

    def test_from_file_and_context_manager(self):
        # create temporary file
        with tempfile.NamedTemporaryFile(delete=False, mode='w', encoding='utf-8') as temp_file:
            temp_file.write("File content\r\nEnd")
            temp_path = temp_file.name

        try:
            with StreamReader.from_file(temp_path) as reader:
                stream_reference = reader.stream
                self.assertFalse(stream_reference.closed)
                
            self.assertTrue(stream_reference.closed)
            
        finally:
            os.remove(temp_path)

    def test_from_file_not_found(self):
        with self.assertRaises(FileNotFoundError):
            StreamReader.from_file("does_not_exist.loon")
        
    def test_destructor_closes_file_stream(self):
        with tempfile.NamedTemporaryFile(delete=False, mode='w', encoding='utf-8') as temp_file:
            temp_file.write("test data")
            temp_path = temp_file.name

        try:
            reader = StreamReader.from_file(temp_path)
            file_stream = reader.stream
            self.assertFalse(file_stream.closed)
            
            del reader
            self.assertTrue(file_stream.closed)
            
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)
