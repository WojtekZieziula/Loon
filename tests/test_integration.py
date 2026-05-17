import unittest
import io
from lexer.stream_reader import StreamReader
from lexer.lexer import Lexer
from parser.error_handler import ErrorHandler
from parser.parser import Parser
from parser.syntax_tree import *

class TestParserLexerIntegration(unittest.TestCase):
    
    def _parse_code(self, code: str) -> tuple[Program, ErrorHandler]:
        """Helper setup method to run the full Lexer -> Parser pipeline."""
        stream = io.StringIO(code)
        reader = StreamReader(stream)
        lexer = Lexer(reader)
        error_handler = ErrorHandler()
        parser = Parser(lexer, error_handler)
        
        program = parser.parse_program()
        return program, error_handler

    # =========================================================================
    # TESTS
    # =========================================================================

    def test_empty_program_with_comments(self):
        code = """
        # This is a comment
        
           # Another comment
           
        """
        program, error_handler = self._parse_code(code)
        
        self.assertFalse(error_handler.has_errors())
        self.assertEqual(len(program.functions), 0)
        self.assertEqual(len(program.enums), 0)

    def test_full_enum_parsing(self):
        code = """
        enum StatusCode {
            OK = 200,
            CREATED,
            ERROR = -500
        }
        """
        program, error_handler = self._parse_code(code)
        
        self.assertFalse(error_handler.has_errors())
        self.assertIn("StatusCode", program.enums)
        
        enum_decl = program.enums["StatusCode"]
        self.assertEqual(len(enum_decl.items), 3)
        self.assertEqual(enum_decl.items[0].name, "OK")
        self.assertEqual(enum_decl.items[0].value, 200)
        self.assertEqual(enum_decl.items[1].name, "CREATED")
        self.assertIsNone(enum_decl.items[1].value)
        self.assertEqual(enum_decl.items[2].name, "ERROR")
        self.assertEqual(enum_decl.items[2].value, -500)

    def test_operator_precedence(self):
        code = """
        calculate() {
            x = 2 + 3 * 4;
        }
        """
        program, error_handler = self._parse_code(code)
        
        self.assertFalse(error_handler.has_errors())
        func = program.functions["calculate"]
        
        stmt = func.body.statements[0]
        self.assertIsInstance(stmt, ExpressionStatement)
        assign_expr = stmt.expression
        self.assertIsInstance(assign_expr, AssignmentExpression)
        
        addition = assign_expr.right
        self.assertIsInstance(addition, AdditionExpression)
        self.assertEqual(addition.left.value, 2)
        
        multiplication = addition.right
        self.assertIsInstance(multiplication, MultiplicationExpression)
        self.assertEqual(multiplication.left.value, 3)
        self.assertEqual(multiplication.right.value, 4)

    def test_complex_control_flow(self):
        code = """
        complex_logic(Fileset items) int {
            count = 0;
            
            try {
                foreach item in items {
                    if (count == 100) {
                        continue;
                    } elif (count < 0) {
                        break;
                    } else {
                        count += 1;
                    }
                }
                
                while (count < 10) {
                    count = count * 2;
                }
            } catch (e == IOError) {
                return -1;
            }
            
            return count;
        }
        """
        program, error_handler = self._parse_code(code)
        
        self.assertFalse(error_handler.has_errors())
        self.assertIn("complex_logic", program.functions)
        func = program.functions["complex_logic"]
        
        self.assertIsInstance(func.return_type, BuiltInTypeNode)
        self.assertEqual(func.return_type.type, BuiltInType.INT)
        
        self.assertEqual(len(func.parameters), 1)
        self.assertIsInstance(func.parameters[0].type_node, BuiltInTypeNode)
        self.assertEqual(func.parameters[0].type_node.type, BuiltInType.FILESET)
        
        self.assertEqual(len(func.body.statements), 3)
        self.assertIsInstance(func.body.statements[1], TryCatchStatement)
        self.assertIsInstance(func.body.statements[2], ReturnStatement)

    def test_method_chaining_and_property_access(self):
        code = """
        main() {
            user.getProfile().address.zipCode = 12345;
        }
        """
        program, error_handler = self._parse_code(code)
        
        self.assertFalse(error_handler.has_errors())
        assign_expr = program.functions["main"].body.statements[0].expression

        self.assertEqual(assign_expr.right.value, 12345)

        prop_access_1 = assign_expr.left
        self.assertIsInstance(prop_access_1, PropertyAccessExpression)
        self.assertEqual(prop_access_1.property_name, "zipCode")

        prop_access_2 = prop_access_1.object_expr
        self.assertIsInstance(prop_access_2, PropertyAccessExpression)
        self.assertEqual(prop_access_2.property_name, "address")
        
        method_call = prop_access_2.object_expr
        self.assertIsInstance(method_call, MethodCallExpression)
        self.assertEqual(method_call.method_name, "getProfile")

        base_expr = method_call.object_expr
        self.assertIsInstance(base_expr, IdentifierExpression)
        self.assertEqual(base_expr.name, "user")

    def test_error_recovery_redefinition(self):
        code = """
        enum Status { OK }
        
        # Redefinition!
        enum Status { ERROR }
        """
        program, error_handler = self._parse_code(code)
        
        self.assertTrue(error_handler.has_errors())
        self.assertIn("Redefinition of identifier 'Status'.", error_handler.errors[0])
        self.assertIn("Status", program.enums)
        self.assertEqual(program.enums["Status"].items[0].name, "OK")

    def test_fatal_syntax_error_aborts(self):
        code = """
        main() {
            x = 10
            y = 20;
        }
        """
        with self.assertRaisesRegex(Exception, "Compilation aborted due to syntax errors."):
            self._parse_code(code)

    def test_lexical_error_aborts(self):
        code = """
        main() {
            @ = 10; # Illegal @ character
        }
        """
        with self.assertRaisesRegex(ValueError, r"\[Lexical Error\]"):
            self._parse_code(code)

    def test_complex_logical_expression(self):
        code = """
        test_logic() {
            x = (a or b) and !c == d;
        }
        """
        program, error_handler = self._parse_code(code)
        
        self.assertFalse(error_handler.has_errors())
        stmt = program.functions["test_logic"].body.statements[0]
        
        assign_expr = stmt.expression
        and_expr = assign_expr.right
        
        self.assertIsInstance(and_expr, AndExpression)
        self.assertIsInstance(and_expr.left, OrExpression)
        
        eq_expr = and_expr.right
        self.assertIsInstance(eq_expr, EqualsExpression)
        self.assertIsInstance(eq_expr.left, LogicalNotExpression)
        self.assertEqual(eq_expr.left.operand.name, "c")

    def test_type_casting_and_unary_operators(self):
        code = """
        test_cast() {
            x = -5 as float + !true as int;
        }
        """
        program, error_handler = self._parse_code(code)
        
        self.assertFalse(error_handler.has_errors())
        stmt = program.functions["test_cast"].body.statements[0]
        
        add_expr = stmt.expression.right
        self.assertIsInstance(add_expr, AdditionExpression)
        
        neg_expr = add_expr.left
        self.assertIsInstance(neg_expr, ArithmeticNegationExpression)
        
        cast1 = neg_expr.operand
        self.assertIsInstance(cast1, CastExpression)
        self.assertIsInstance(cast1.target_type, BuiltInTypeNode)
        self.assertEqual(cast1.target_type.type, BuiltInType.FLOAT)
        self.assertEqual(cast1.operand.value, 5)
        
        not_expr = add_expr.right
        self.assertIsInstance(not_expr, LogicalNotExpression)
        
        cast2 = not_expr.operand
        self.assertIsInstance(cast2, CastExpression)
        self.assertIsInstance(cast2.target_type, BuiltInTypeNode)
        self.assertEqual(cast2.target_type.type, BuiltInType.INT)
        self.assertEqual(cast2.operand.value, True)

    def test_function_with_many_parameters_and_complex_return(self):
        code = """
        process(int a, float b, string c, bool d) int {
            return (a + b as int) * 10;
        }
        """
        program, error_handler = self._parse_code(code)
        
        self.assertFalse(error_handler.has_errors())
        func = program.functions["process"]
        
        self.assertEqual(len(func.parameters), 4)
        
        self.assertEqual(func.parameters[0].type_node.type, BuiltInType.INT)
        self.assertEqual(func.parameters[1].type_node.type, BuiltInType.FLOAT)
        self.assertEqual(func.parameters[2].type_node.type, BuiltInType.STRING)
        self.assertEqual(func.parameters[3].type_node.type, BuiltInType.BOOL)
        
        self.assertIsInstance(func.return_type, BuiltInTypeNode)
        self.assertEqual(func.return_type.type, BuiltInType.INT)
        
        return_stmt = func.body.statements[0]
        self.assertIsInstance(return_stmt, ReturnStatement)
        self.assertIsInstance(return_stmt.expression, MultiplicationExpression)

    def test_assignment_variations(self):
        code = """
        test_assignments() {
            a = 1;
            b += 2;
            c -= 3;
            d *= 4;
            e /= 5;
        }
        """
        program, error_handler = self._parse_code(code)
        
        self.assertFalse(error_handler.has_errors())
        stmts = program.functions["test_assignments"].body.statements
        
        self.assertEqual(len(stmts), 5)
        self.assertIsInstance(stmts[0].expression, AssignmentExpression)
        self.assertIsInstance(stmts[1].expression, AddAssignmentExpression)
        self.assertIsInstance(stmts[2].expression, SubtractAssignmentExpression)
        self.assertIsInstance(stmts[3].expression, MultiplyAssignmentExpression)
        self.assertIsInstance(stmts[4].expression, DivideAssignmentExpression)

    def test_integration_expression_parentheses_override(self):
        code = """
        test_math() {
            result = (a + b) * c;
        }
        """
        program, error_handler = self._parse_code(code)
        
        self.assertFalse(error_handler.has_errors())
        stmt = program.functions["test_math"].body.statements[0]
        
        mul_expr = stmt.expression.right
        
        self.assertIsInstance(mul_expr, MultiplicationExpression)
        
        self.assertIsInstance(mul_expr.left, AdditionExpression)
        self.assertEqual(mul_expr.left.left.name, "a")
        self.assertEqual(mul_expr.left.right.name, "b")
        
        self.assertEqual(mul_expr.right.name, "c")

    def test_integration_expression_logical_relational_chain(self):
        code = """
        test_logic() {
            flag = a < b and c == d;
        }
        """
        program, error_handler = self._parse_code(code)
        
        self.assertFalse(error_handler.has_errors())
        stmt = program.functions["test_logic"].body.statements[0]
        
        and_expr = stmt.expression.right
        
        self.assertIsInstance(and_expr, AndExpression)
        
        self.assertIsInstance(and_expr.left, LessThanExpression)
        self.assertEqual(and_expr.left.left.name, "a")
        self.assertEqual(and_expr.left.right.name, "b")
        
        self.assertIsInstance(and_expr.right, EqualsExpression)
        self.assertEqual(and_expr.right.left.name, "c")
        self.assertEqual(and_expr.right.right.name, "d")

    def test_integration_expression_method_call_in_math(self):
        code = """
        test_calls() {
            val = foo(a + 1) * 2;
        }
        """
        program, error_handler = self._parse_code(code)
        
        self.assertFalse(error_handler.has_errors())
        stmt = program.functions["test_calls"].body.statements[0]
        
        mul_expr = stmt.expression.right
        
        self.assertIsInstance(mul_expr, MultiplicationExpression)
        
        self.assertIsInstance(mul_expr.left, FunctionCallExpression)
        self.assertEqual(mul_expr.left.function_name, "foo")
        
        arg_expr = mul_expr.left.arguments[0]
        self.assertIsInstance(arg_expr, AdditionExpression)
        self.assertEqual(arg_expr.left.name, "a")
        self.assertEqual(arg_expr.right.value, 1)
        
        self.assertEqual(mul_expr.right.value, 2)

if __name__ == '__main__':
    unittest.main()
