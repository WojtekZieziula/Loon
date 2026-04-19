import unittest
import os
import tempfile
from stream_reader import StreamReader

class TestStreamReader(unittest.TestCase):

    def _consume_stream(self, reader: StreamReader) -> str:
        """
        Helper method - safely consumes the rest of the stream and returns it as a string.
        """
        if reader.current_char is None:
            return ""
            
        result = reader.current_char
        while reader.peek() is not None:
            reader.advance()
            result += reader.current_char
            
        return result

    def test_raw_string_initialization(self):
        with StreamReader.from_string("abc") as reader:
            self.assertEqual(reader.current_char, 'a')
            self.assertEqual(reader.line, 1)
            self.assertEqual(reader.column, 1)
            self.assertEqual(reader.offset, 0)

    def test_empty_string_initialization(self):
        with StreamReader.from_string("") as reader:
            self.assertIsNone(reader.current_char)
            self.assertEqual(reader.offset, 0)
            self.assertEqual(reader.line, 1)
            self.assertEqual(reader.column, 1)

    def test_bom_removal(self):
        with StreamReader.from_string("\ufeffprint('test');") as reader:
            self.assertEqual(reader.current_char, 'p')
            self.assertEqual(reader.offset, 0)

            self.assertEqual(self._consume_stream(reader), "print('test');")

    def test_crlf_normalization(self):
        with StreamReader.from_string("line1\r\nline2\r\nline3") as reader:
            self.assertEqual(self._consume_stream(reader), "line1\nline2\nline3")

    def test_advance_and_tracking(self):
        with StreamReader.from_string("ab\nbc") as reader:
            # 'a'
            self.assertEqual(reader.current_char, 'a')
            self.assertEqual((reader.line, reader.column), (1, 1))
            self.assertEqual(reader.offset, 0)

            # 'b'
            reader.advance()
            self.assertEqual(reader.current_char, 'b')
            self.assertEqual((reader.line, reader.column), (1, 2))
            self.assertEqual(reader.offset, 1)
            
            #'\n'
            reader.advance()
            self.assertEqual(reader.current_char, '\n')
            self.assertEqual((reader.line, reader.column), (1, 3))
            self.assertEqual(reader.offset, 2)
            
            # 'b'
            reader.advance()
            self.assertEqual(reader.current_char, 'b')
            self.assertEqual((reader.line, reader.column), (2, 1))
            self.assertEqual(reader.offset, 3)

            # 'c'
            reader.advance()
            self.assertEqual(reader.current_char, 'c')
            self.assertEqual((reader.line, reader.column), (2, 2))
            self.assertEqual(reader.offset, 4)

            # EOF
            reader.advance()
            self.assertIsNone(reader.current_char)
            self.assertEqual(reader.offset, 5)

    def test_peek(self):
        with StreamReader.from_string("xyz") as reader:
            self.assertEqual(reader.current_char, 'x')
            self.assertEqual(reader.peek(), 'y')
            
            # ensure that peek did not advance the pointer
            self.assertEqual(reader.current_char, 'x')
            self.assertEqual(reader.offset, 0)
            
            reader.advance() # 'y'
            reader.advance() # 'z'

            self.assertIsNone(reader.peek())

    def test_from_file_factory(self):
        # create a temporary test file to avoid cluttering the disk
        with tempfile.NamedTemporaryFile(delete=False, mode='w', encoding='utf-8') as temp_file:
            temp_file.write("\ufeffFile content\r\nEnd")
            temp_path = temp_file.name

        try:
            with StreamReader.from_file(temp_path) as reader:
                self.assertEqual(reader.current_char, 'F')
                
                self.assertEqual(self._consume_stream(reader), "File content\nEnd")
            
            self.assertTrue(reader.stream.closed)
            
        finally:
            # cleanup
            os.remove(temp_path)
