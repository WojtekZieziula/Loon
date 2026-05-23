from typing import Any, List, Dict

from parser.visitor import Visitor
from parser.syntax_tree import *

from interpreter.environment import Environment, BuiltInFunction
from interpreter.loon_types import LoonEnum, LoonEnumItem
from interpreter.exceptions import SemanticError


class InterpreterVisitor(Visitor):
    def __init__(self, entry_function_name: str = ""):
        self.entry_function_name = entry_function_name
        self.environment = Environment()

        # RETURN FLAGS
        self.should_return = False
        self.return_value = None

        # LOOP FLAGS
        self.should_break = False
        self.should_continue = False
        self.loop_depth = 0

    def visit_BuiltInTypeNode(self, node: BuiltInTypeNode) -> Any:
        return node.type
    
    def visit_CustomTypeNode(self, node: CustomTypeNode) -> str:
        return node.name

    def visit_Program(self, programNode: Program) -> Any:
        # TODO: dodawanie built-inow, 
        # trzeba bedzie dodac wszystkie jakie sa i wymyslic jakis lepszy interfejs
        self.environment.try_add("print", BuiltInFunction("print", lambda args: print(*args)))

        for enum_node in programNode.enums.values():
            enum_node.accept(self)

        # user-declared funtions
        for func_name, func_node in programNode.functions.items():
            if not self.environment.try_add(func_name, func_node):
                raise SemanticError(f"Redefinition of built-in function: '{func_name}'")

        target_function_node = self.environment.get(self.entry_function_name)
        if not target_function_node:
            raise SemanticError(f"Function '{self.entry_function_name}' not found.")

        # entry-point call (for now without args)
        self.environment.push_call_context([])
        result = target_function_node.accept(self)
        self.environment.pop_call_context()

        return result

    def _validate_type(self, expected_type: Any, arg_value: Any) -> None:
        if type(expected_type) is BuiltInType:
            python_type_map = {
                int: BuiltInType.INT, float: BuiltInType.FLOAT,
                bool: BuiltInType.BOOL, str: BuiltInType.STRING
            }
            actual_type = python_type_map.get(type(arg_value))
            if actual_type != expected_type:
                actual_name = actual_type.name.lower() if actual_type else type(arg_value).__name__
                raise SemanticError(f"Type mismatch: expected '{expected_type.name.lower()}', got '{actual_name}'.")

        elif type(expected_type) is str:
            if type(arg_value) is not LoonEnumItem or arg_value.type_name != expected_type:
                actual_name = arg_value.type_name if type(arg_value) is LoonEnumItem else type(arg_value).__name__
                raise SemanticError(f"Type mismatch: expected enum '{expected_type}', got '{actual_name}'.")

    def visit_FunctionDeclaration(self, node: FunctionDeclaration) -> Any:
        function_context = self.environment.get_call_context()
        
        if len(function_context.arguments) != len(node.parameters):
            raise SemanticError(f"Expected {len(node.parameters)} args, got {len(function_context.arguments)}.")
            
        for param_node, arg_value in zip(node.parameters, function_context.arguments):
            param_name, expected_type = param_node.accept(self)
            self._validate_type(expected_type, arg_value)
            function_context.add_local_variable(param_name, arg_value)

        prev_should_return = self.should_return
        prev_return_value = self.return_value
        
        self.should_return = False
        self.return_value = None

        node.body.accept(self)
        result = self.return_value

        if node.return_type:
            expected_return_type = node.return_type.accept(self)
            if result is None:
                raise SemanticError(f"Function '{node.name}' must return a value of type '{expected_return_type}'.")
            self._validate_type(expected_return_type, result)
        elif result is not None:
            raise SemanticError(f"Function '{node.name}' does not declare a return type, but returned a value.")

        self.should_return = prev_should_return
        self.return_value = prev_return_value

        return result

    def visit_EnumDeclaration(self, node: EnumDeclaration) -> Any:
        loon_enum = LoonEnum(node.name)
        
        for item_node in node.items:
            item_name, item_value = item_node.accept(self)    
            loon_enum.add_item(item_name, item_value)
            
        if not self.environment.try_add(node.name, loon_enum):
            raise SemanticError(f"Redefinition of identifier: '{node.name}'")
            
        return None

    def visit_EnumItem(self, node: EnumItem) -> tuple[str, int]:
        return node.name, node.value

    def visit_Parameter(self, node: Parameter) -> tuple[str, Any]:
        expected_type = node.type_node.accept(self)
        return node.name, expected_type

    def visit_Block(self, node: Block) -> Any:
        for stmt in node.statements:
            stmt.accept(self)
            
            if self.should_return or self.should_break or self.should_continue:
                break
        return None

    def visit_ElifBlock(self, node: ElifBlock) -> bool:
        if self._cast_to_bool(node.condition.accept(self)):
            node.body.accept(self)
            return True
        return False

    def visit_CatchBlock(self, node):
        pass

    def visit_IfStatement(self, node: IfStatement) -> Any:
        if self._cast_to_bool(node.condition.accept(self)):
            node.body.accept(self)
            return None
            
        for elif_block in node.elif_blocks:
            if elif_block.accept(self):
                return None
                
        if node.else_body:
            node.else_body.accept(self)
            
        return None

    def visit_WhileStatement(self, node: WhileStatement) -> None:
        self.loop_depth += 1

        while self._cast_to_bool(node.condition.accept(self)):
            node.body.accept(self)

            if self.should_return:
                break
            
            if self.should_break:
                self.should_break = False
                break
        
            if self.should_continue:
                self.should_continue = False

        self.loop_depth -= 1
        return None

    def visit_ForeachStatement(self, node):
        pass

    def visit_TryCatchStatement(self, node):
        pass

    def visit_ReturnStatement(self, node: ReturnStatement) -> None:
        self.should_return = True
        self.return_value = node.expression.accept(self) if node.expression else None
        # tu chyba bedzie do poprawki jeszcze

    def visit_BreakStatement(self, node: BreakStatement) -> None:
        if self.loop_depth == 0:
            raise SemanticError("'break' statement must be inside a loop.")
        self.should_break = True

    def visit_ContinueStatement(self, node: ContinueStatement) -> None:
        if self.loop_depth == 0:
            raise SemanticError("'continue' statement must be inside a loop.")
        self.should_continue = True

    def visit_ExpressionStatement(self, node: ExpressionStatement) -> Any:
        node.expression.accept(self)
        return None

    def visit_AssignmentExpression(self, node: AssignmentExpression) -> Any:
        if not isinstance(node.left, IdentifierExpression):
            raise SemanticError("L-Value violation: Left side must be an identifier.")
        
        var_name = node.left.name
        value = node.right.accept(self)

        current_context = self.environment.get_call_context()
        current_context.add_local_variable(var_name, value)

        return value
    
    def _get_lvalue_name(self, node: Expression) -> str:
        if not isinstance(node, IdentifierExpression):
            raise SemanticError("L-Value violation: Left side must be an identifier.")
        return node.name

    def visit_AddAssignmentExpression(self, node: AddAssignmentExpression) -> Any:
        var_name = self._get_lvalue_name(node.left)
        left_val = node.left.accept(self)
        right_val = node.right.accept(self)
        type_left, type_right = type(left_val), type(right_val)
        
        if type_left in (int, float) and type_right in (int, float):
            result = left_val + right_val
        elif type_left is str and type_right is str:
            result = left_val + right_val
        # TODO: more types
        else:
            raise SemanticError(f"Type mismatch in '+=' for types '{type_left.__name__}' and '{type_right.__name__}'.")
            
        self.environment.get_call_context().variables[var_name] = result
        return result

    def visit_SubtractAssignmentExpression(self, node: SubtractAssignmentExpression) -> Any:
        var_name = self._get_lvalue_name(node.left)
        left_val = node.left.accept(self)
        right_val = node.right.accept(self)
        type_left, type_right = type(left_val), type(right_val)
        
        if type_left in (int, float) and type_right in (int, float):
            result = left_val - right_val
        # TODO: other types
        else:
            raise SemanticError(f"Type mismatch in '-=' for types '{type_left.__name__}' and '{type_right.__name__}'.")
            
        self.environment.get_call_context().variables[var_name] = result
        return result

    def visit_MultiplyAssignmentExpression(self, node: MultiplyAssignmentExpression) -> Any:
        var_name = self._get_lvalue_name(node.left)
        left_val = node.left.accept(self)
        right_val = node.right.accept(self)
        type_left, type_right = type(left_val), type(right_val)
        
        if type_left in (int, float) and type_right in (int, float):
            result = left_val * right_val
        # TODO: More types?
        else:
            raise SemanticError(f"Type mismatch in '*=' for types '{type_left.__name__}' and '{type_right.__name__}'.")
            
        self.environment.get_call_context().variables[var_name] = result
        return result

    def visit_DivideAssignmentExpression(self, node: DivideAssignmentExpression) -> Any:
        var_name = self._get_lvalue_name(node.left)
        left_val = node.left.accept(self)
        right_val = node.right.accept(self)
        type_left, type_right = type(left_val), type(right_val)
        
        if type_left in (int, float) and type_right in (int, float):
            if right_val == 0:
                raise SemanticError("Runtime Error: Division by zero (ArithmeticError).")
            result = left_val // right_val if (type_left is int and type_right is int) else left_val / right_val
        # TODO
        else:
            raise SemanticError(f"Type mismatch in '/=' for types '{type_left.__name__}' and '{type_right.__name__}'.")
            
        self.environment.get_call_context().variables[var_name] = result
        return result

    def visit_OrExpression(self, node):
        left_val = node.left.accept(self)

        if self._cast_to_bool(left_val):
            return True
        
        right_val = node.right.accept(self)
        return self._cast_to_bool(right_val)

    def visit_AndExpression(self, node: AndExpression) -> Any:
        left_val = node.left.accept(self)

        if not self._cast_to_bool(left_val):
            return False
        
        right_val = node.right.accept(self)
        return self._cast_to_bool(right_val)

    def visit_EqualsExpression(self, node):
        left_val = node.left.accept(self)
        right_val = node.right.accept(self)

        type_left = type(left_val)
        type_right = type(right_val)

        if type_left in (int, float) and type_right in (int, float):
            return left_val == right_val
        
        if type_left is str and type_right is str:
            return left_val == right_val
        
        # TODO: add equals method to EnumItem?
        if type_left is LoonEnumItem and type_right is LoonEnumItem:
            if left_val.type_name != right_val.type_name:
                raise SemanticError(f"Type mismatch. Cannot compare enum '{left_val.type_name}' with enum '{right_val.type_name}'.")
            return left_val.value == right_val.value
        
        # TODO: Error, File, Directory, Fileset

        raise SemanticError(f"Type mismatch. Cannot apply operator '==' to types '{type_left.__name__}' and '{type_right.__name__}'.")

    def visit_NotEqualsExpression(self, node: NotEqualsExpression) -> Any:
        left_val = node.left.accept(self)
        right_val = node.right.accept(self)
        
        type_left = type(left_val)
        type_right = type(right_val)

        if type_left in (int, float) and type_right in (int, float):
            return left_val != right_val
            
        if type_left is str and type_right is str:
            return left_val != right_val

        # TODO: Enum, Error, File, Directory

        raise SemanticError(f"Type mismatch. Cannot apply operator '!=' to types '{type_left.__name__}' and '{type_right.__name__}'.")

    def visit_LessThanExpression(self, node: LessThanExpression) -> Any:
        left_val = node.left.accept(self)
        right_val = node.right.accept(self)
        type_left = type(left_val)
        type_right = type(right_val)

        if type_left in (int, float) and type_right in (int, float):
            return left_val < right_val
            
        raise SemanticError(f"Type mismatch. Cannot apply operator '<' to types '{type_left.__name__}' and '{type_right.__name__}'.")

    def visit_LessThanOrEqualExpression(self, node: LessThanOrEqualExpression) -> Any:
        left_val = node.left.accept(self)
        right_val = node.right.accept(self)
        type_left = type(left_val)
        type_right = type(right_val)

        if type_left in (int, float) and type_right in (int, float):
            return left_val <= right_val
            
        raise SemanticError(f"Type mismatch. Cannot apply operator '<=' to types '{type_left.__name__}' and '{type_right.__name__}'.")

    def visit_GreaterThanExpression(self, node: GreaterThanExpression) -> Any:
        left_val = node.left.accept(self)
        right_val = node.right.accept(self)
        type_left = type(left_val)
        type_right = type(right_val)

        if type_left in (int, float) and type_right in (int, float):
            return left_val > right_val
            
        raise SemanticError(f"Type mismatch. Cannot apply operator '>' to types '{type_left.__name__}' and '{type_right.__name__}'.")

    def visit_GreaterThanOrEqualExpression(self, node: GreaterThanOrEqualExpression) -> Any:
        left_val = node.left.accept(self)
        right_val = node.right.accept(self)
        type_left = type(left_val)
        type_right = type(right_val)

        if type_left in (int, float) and type_right in (int, float):
            return left_val >= right_val
            
        raise SemanticError(f"Type mismatch. Cannot apply operator '>=' to types '{type_left.__name__}' and '{type_right.__name__}'.")

    def visit_IsExpression(self, node: IsExpression) -> Any:
        left_val = node.left.accept(self)
        target_type = node.right.accept(self)

        type_mapping = {
            BuiltInType.INT: int,
            BuiltInType.FLOAT: float,
            BuiltInType.STRING: str,
            BuiltInType.BOOL: bool,
            # TODO: File, Directory, Fileset i Error
        }

        if target_type in type_mapping:
            return type(left_val) is type_mapping[target_type]
        
        if isinstance(target_type, str):
            return type(left_val) is LoonEnumItem and left_val.type_name == target_type

        return False

    def visit_AdditionExpression(self, node: AdditionExpression) -> Any:
        left_val = node.left.accept(self)
        right_val = node.right.accept(self)
        type_left = type(left_val)
        type_right = type(right_val)

        if type_left in (int, float) and type_right in (int, float):
            # TODO: Overflow check
            return left_val + right_val
        
        if type_left is str and type_right is str:
            # TODO: Check str max-length? idk if it's valid
            return left_val + right_val
        
        # TODO: Fileset + Fileset, Fileset + File (returns new Fileset)

        raise SemanticError(f"Type mismatch. Cannot apply operator '+' to types '{type_left.__name__}' and '{type_right.__name__}'.")
        
    def visit_SubtractionExpression(self, node: SubtractionExpression) -> Any:
        left_val = node.left.accept(self)
        right_val = node.right.accept(self)
        type_left = type(left_val)
        type_right = type(right_val)

        if type_left in (int, float) and type_right in (int, float):
            # TODO: Overflow check
            return left_val - right_val

        # TODO: Fileset - Fileset, Fileset - File, Fileset - Directory

        raise SemanticError(f"Type mismatch. Cannot apply operator '-' to types '{type_left.__name__}' and '{type_right.__name__}'.")

    def visit_MultiplicationExpression(self, node: MultiplicationExpression) -> Any:
        left_val = node.left.accept(self)
        right_val = node.right.accept(self)
        
        type_left = type(left_val)
        type_right = type(right_val)

        if type_left in (int, float) and type_right in (int, float):
            # TODO: Overflow check
            return left_val * right_val
        
        raise SemanticError(f"Type mismatch. Cannot apply operator '*' to types '{type_left.__name__}' and '{type_right.__name__}'.")

    def visit_DivisionExpression(self, node: DivisionExpression) -> Any:
        left_val = node.left.accept(self)
        right_val = node.right.accept(self)
        
        type_left = type(left_val)
        type_right = type(right_val)

        if type_left in (int, float) and type_right in (int, float):
            if right_val == 0:
                # TODO: change to ArithmeticError
                raise SemanticError("Runtime Error: Division by zero (ArithmeticError).")
            
            if type_left is int and type_right is int:
                return left_val // right_val # int division
            else:
                return left_val / right_val  # float division

        raise SemanticError(f"Type mismatch. Cannot apply operator '/' to types '{type_left.__name__}' and '{type_right.__name__}'.")

    def visit_ArithmeticNegationExpression(self, node: ArithmeticNegationExpression) -> Any:
        val = node.operand.accept(self)
        val_type = type(val)

        if val_type in (int, float):
            # TODO: overflow check
            return -val

        raise SemanticError(f"Type mismatch. Cannot apply unary operator '-' to type '{val_type.__name__}'.")

    def visit_LogicalNotExpression(self, node: LogicalNotExpression) -> Any:
        val = node.operand.accept(self)
        return not self._cast_to_bool(val)

    def _cast_to_bool(self, val: Any) -> bool:
        val_type = type(val)

        if val_type in (int, float, bool, str):
            return bool(val)
        
        # TODO: Fileset, true if count > 0
        # TODO: File, Directory, true if exists
    
        raise SemanticError(f"Type mismatch. Cannot implicitly cast '{val_type.__name__}' to bool.")

    def visit_IntLiteralExpression(self, node: IntLiteralExpression) -> Any:
        return node.value
    
    def visit_FloatLiteralExpression(self, node: FloatLiteralExpression) -> Any:
        return node.value

    def visit_BoolLiteralExpression(self, node: BoolLiteralExpression) -> Any:
        return node.value

    def visit_StringLiteralExpression(self, node: StringLiteralExpression) -> Any:
        return node.value
    
    def visit_CastExpression(self, node: CastExpression) -> Any:
        val = node.operand.accept(self)
        target_type = node.target_type.accept(self)
        val_type = type(val)

        if target_type == BuiltInType.STRING:
            if val_type in (int, float):
                return str(val)
            if val_type is bool:
                return "true" if val else "false"
            if val_type is LoonEnumItem:
                return val.item_name
            raise SemanticError(f"Cannot explicitly cast '{val_type.__name__}' to string.")

        elif target_type == BuiltInType.INT:
            if val_type is float:
                return int(val)
            if val_type is str:
                try:
                    return int(val)
                except ValueError:
                    # TODO: ValueError
                    raise SemanticError("Runtime Error: Invalid format for int cast (ValueError).")
            if val_type is LoonEnumItem:
                return val.value
            raise SemanticError(f"Cannot explicitly cast '{val_type.__name__}' to int.")

        elif target_type == BuiltInType.FLOAT:
            if val_type is int:
                return float(val)
            if val_type is str:
                try:
                    return float(val)
                except ValueError:
                    raise SemanticError("Runtime Error: Invalid format for float cast (ValueError).")
            raise SemanticError(f"Cannot explicitly cast '{val_type.__name__}' to float.")

        elif target_type == BuiltInType.BOOL:
            return self._cast_to_bool(val)

        raise SemanticError(f"Unsupported explicit cast to type '{target_type}'.")

    def visit_IdentifierExpression(self, node: IdentifierExpression) -> Any:
        global_val = self.environment.get(node.name)
        if global_val:
            return global_val
        
        current_context = self.environment.get_call_context()
        if node.name in current_context.variables:
            return current_context.variables[node.name]
        
        raise SemanticError(f"Reference to an undeclared variable: '{node.name}'.")

    def visit_FunctionCallExpression(self, node: FunctionCallExpression) -> Any:
        target_function_node = self.environment.get(node.function_name)
        if not target_function_node:
            raise SemanticError(f"Function '{node.function_name}' is not defined.")
            
        evaluated_args = [arg.accept(self) for arg in node.arguments]

        self.environment.push_call_context(evaluated_args)

        result = target_function_node.accept(self)

        self.environment.pop_call_context()

        return result

    def visit_PropertyAccessExpression(self, node: PropertyAccessExpression) -> Any:
        left_obj = node.object_expr.accept(self)
        
        if type(left_obj) is LoonEnum:
            if node.property_name in left_obj.items:
                return left_obj.items[node.property_name]
            else:
                raise SemanticError(f"Enum '{left_obj.type_name}' has no member named '{node.property_name}'.")
                
        # TODO: atributes for files etc.
        
        raise SemanticError(f"Cannot access property '{node.property_name}' on type '{type(left_obj).__name__}'.")

    def visit_MethodCallExpression(self, node):
        pass 
    