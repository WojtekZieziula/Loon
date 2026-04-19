import unittest
import os
import tempfile
from stream_reader import StreamReader

class TestStreamReader(unittest.TestCase):

    def test_raw_string_initialization(self):
        reader = StreamReader("abc")
        self.assertEqual(reader.current_char, 'a')
        self.assertEqual(reader.line, 1)
        self.assertEqual(reader.column, 1)
        self.assertEqual(reader.offset, 0)

    def test_empty_string_initialization(self):
        reader = StreamReader("")
        self.assertIsNone(reader.current_char)
        self.assertEqual(reader.offset, 0)
        self.assertEqual(reader.line, 1)
        self.assertEqual(reader.column, 1)

    def test_bom_removal(self):
        reader = StreamReader("\ufeffprint('test');")
        self.assertEqual(reader.current_char, 'p')
        self.assertEqual(reader.source_code, "print('test');")

    def test_crlf_normalization(self):
        """Tests the normalization of Windows CRLF (\r\n) to Linux LF (\n)."""
        reader = StreamReader("line1\r\nline2\r\nline3")
        self.assertEqual(reader.source_code, "line1\nline2\nline3")

    def test_advance_and_tracking(self):
        reader = StreamReader("ab\nbc")
        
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
        reader = StreamReader("xyz")
        
        self.assertEqual(reader.current_char, 'x')
        self.assertEqual(reader.peek(), 'y')
        
        # ensure that peek did not advance the pointer
        self.assertEqual(reader.current_char, 'x')
        self.assertEqual(reader.offset, 0)
        
        reader.advance() # 'y'
        reader.advance() # 'z'

        self.assertIsNone(reader.peek())

    def test_from_file_factory(self):
        """Tests creating a Reader from a file using the Factory Method."""
        # Create a temporary test file to avoid cluttering the disk
        with tempfile.NamedTemporaryFile(delete=False, mode='w', encoding='utf-8') as temp_file:
            temp_file.write("\ufeffFile content\r\nEnd")
            temp_path = temp_file.name

        try:
            reader = StreamReader.from_file(temp_path)

            self.assertEqual(reader.source_code, "File content\nEnd")
            self.assertEqual(reader.current_char, 'F')
        finally:
            # cleanup
            os.remove(temp_path)
