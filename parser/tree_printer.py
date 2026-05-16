from contextlib import contextmanager
from parser.visitor import Visitor
from parser.syntax_tree import *

class TreePrinterVisitor(Visitor):
    def __init__(self):
        self.prefix = ""
        self.current_prefix = ""
        self.current_label = ""

    def print_node(self, node_name: str, pos: Position | None, extra: str = ""):
        pos_str = f" <line:{pos.line}, col:{pos.column}>" if pos else ""
        extra_str = f" {extra}" if extra else ""
        label_str = f"{self.current_label}: " if self.current_label else ""
        
        print(f"{self.current_prefix}{label_str}{node_name}{pos_str}{extra_str}")
        self.current_label = ""

    @contextmanager
    def branch(self, label: str, is_last: bool):
        old_prefix = self.prefix
        self.current_prefix = self.prefix + ("`- " if is_last else "|- ")
        self.prefix = self.prefix + ("   " if is_last else "|  ")
        self.current_label = label
        try:
            yield
        finally:
            self.prefix = old_prefix
            self.current_label = ""

    # =========================================================================
    # TYPE NODES
    # =========================================================================

    def visit_BuiltInTypeNode(self, node: BuiltInTypeNode) -> None:
        self.print_node("BuiltInTypeNode", node.position, f"'{node.type.name}'")

    def visit_CustomTypeNode(self, node: CustomTypeNode) -> None:
        self.print_node("CustomTypeNode", node.position, f"'{node.name}'")

    # =========================================================================
    # CORE STRUCTURES
    # =========================================================================

    def visit_Program(self, node: Program) -> None:
        self.print_node("Program", None)
        
        enums = list(node.enums.values())
        functions = list(node.functions.values())
        total = len(enums) + len(functions)
        idx = 0
        
        for enum in enums:
            idx += 1
            with self.branch("enum", idx == total):
                enum.accept(self)
                
        for function in functions:
            idx += 1
            with self.branch("function", idx == total):
                function.accept(self)

    def visit_FunctionDeclaration(self, node: FunctionDeclaration) -> None:
        self.print_node("FunctionDeclaration", node.position, f"'{node.name}'")
        
        if node.return_type:
            with self.branch("return_type", False):
                node.return_type.accept(self)
                
        for parameter in node.parameters:
            with self.branch("parameter", False):
                parameter.accept(self)
        
        with self.branch("body", True):
            node.body.accept(self)

    def visit_EnumDeclaration(self, node: EnumDeclaration) -> None:
        self.print_node("EnumDeclaration", node.position, f"'{node.name}'")
        for i, item in enumerate(node.items):
            with self.branch("item", i == len(node.items) - 1):
                item.accept(self)

    def visit_EnumItem(self, node: EnumItem) -> None:
        val_str = f" = {node.value}" if node.value is not None else ""
        self.print_node("EnumItem", node.position, f"'{node.name}'{val_str}")

    def visit_Parameter(self, node: Parameter) -> None:
        self.print_node("Parameter", node.position, f"'{node.name}'")
        with self.branch("type", node.default_value is None):
            node.type_node.accept(self)
        if node.default_value:
            with self.branch("default_value", True):
                node.default_value.accept(self)

    def visit_Block(self, node: Block) -> None:
        self.print_node("Block", node.position)
        for i, stmt in enumerate(node.statements):
            with self.branch("statement", i == len(node.statements) - 1):
                stmt.accept(self)

    # =========================================================================
    # STATEMENTS
    # =========================================================================

    def visit_IfStatement(self, node: IfStatement) -> None:
        self.print_node("IfStatement", node.position)
        has_elif = len(node.elif_blocks) > 0
        has_else = node.else_body is not None
        
        with self.branch("condition", False):
            node.condition.accept(self)
        
        with self.branch("body", not has_elif and not has_else):
            node.body.accept(self)
            
        for i, elif_b in enumerate(node.elif_blocks):
            is_last = (i == len(node.elif_blocks) - 1) and not has_else
            with self.branch("elif_block", is_last):
                elif_b.accept(self)
                
        if has_else:
            with self.branch("else_body", True):
                node.else_body.accept(self)

    def visit_ElifBlock(self, node: ElifBlock) -> None:
        self.print_node("ElifBlock", node.position)
        with self.branch("condition", False):
            node.condition.accept(self)
        with self.branch("body", True):
            node.body.accept(self)

    def visit_WhileStatement(self, node: WhileStatement) -> None:
        self.print_node("WhileStatement", node.position)
        with self.branch("condition", False):
            node.condition.accept(self)
        with self.branch("body", True):
            node.body.accept(self)

    def visit_ForeachStatement(self, node: ForeachStatement) -> None:
        self.print_node("ForeachStatement", node.position, f"iterator: '{node.iterator_name}'")
        with self.branch("collection", False):
            node.collection.accept(self)
        with self.branch("body", True):
            node.body.accept(self)

    def visit_TryCatchStatement(self, node: TryCatchStatement) -> None:
        self.print_node("TryCatchStatement", node.position)
        has_catches = len(node.catch_blocks) > 0
        
        with self.branch("try_block", not has_catches):
            node.try_block.accept(self)
            
        for i, catch_block in enumerate(node.catch_blocks):
            with self.branch("catch_block", i == len(node.catch_blocks) - 1):
                catch_block.accept(self)

    def visit_CatchBlock(self, node: CatchBlock) -> None:
        alias_str = f" as '{node.error_alias}'" if node.error_alias else ""
        self.print_node("CatchBlock", node.position, f"'{node.error_name}'{alias_str}")
        with self.branch("body", True):
            node.body.accept(self)

    def visit_ReturnStatement(self, node: ReturnStatement) -> None:
        self.print_node("ReturnStatement", node.position)
        if node.expression:
            with self.branch("expression", True):
                node.expression.accept(self)

    def visit_ExpressionStatement(self, node: ExpressionStatement) -> None:
        self.print_node("ExpressionStatement", node.position)
        with self.branch("expression", True):
            node.expression.accept(self)

    def visit_BreakStatement(self, node: BreakStatement) -> None:
        self.print_node("BreakStatement", node.position)

    def visit_ContinueStatement(self, node: ContinueStatement) -> None:
        self.print_node("ContinueStatement", node.position)

    # =========================================================================
    # BINARY & ASSIGNMENT EXPRESSIONS
    # =========================================================================

    def visit_AssignmentExpression(self, node: AssignmentExpression) -> None:
        self.print_node("AssignmentExpression", node.position, "'='")
        with self.branch("left", False): node.left.accept(self)
        with self.branch("right", True): node.right.accept(self)

    def visit_AddAssignmentExpression(self, node: AddAssignmentExpression) -> None:
        self.print_node("AddAssignmentExpression", node.position, "'+='")
        with self.branch("left", False): node.left.accept(self)
        with self.branch("right", True): node.right.accept(self)

    def visit_SubtractAssignmentExpression(self, node: SubtractAssignmentExpression) -> None:
        self.print_node("SubtractAssignmentExpression", node.position, "'-='")
        with self.branch("left", False): node.left.accept(self)
        with self.branch("right", True): node.right.accept(self)

    def visit_MultiplyAssignmentExpression(self, node: MultiplyAssignmentExpression) -> None:
        self.print_node("MultiplyAssignmentExpression", node.position, "'*='")
        with self.branch("left", False): node.left.accept(self)
        with self.branch("right", True): node.right.accept(self)

    def visit_DivideAssignmentExpression(self, node: DivideAssignmentExpression) -> None:
        self.print_node("DivideAssignmentExpression", node.position, "'/='")
        with self.branch("left", False): node.left.accept(self)
        with self.branch("right", True): node.right.accept(self)

    def visit_OrExpression(self, node: OrExpression) -> None:
        self.print_node("OrExpression", node.position, "'or'")
        with self.branch("left", False): node.left.accept(self)
        with self.branch("right", True): node.right.accept(self)

    def visit_AndExpression(self, node: AndExpression) -> None:
        self.print_node("AndExpression", node.position, "'and'")
        with self.branch("left", False): node.left.accept(self)
        with self.branch("right", True): node.right.accept(self)

    def visit_EqualsExpression(self, node: EqualsExpression) -> None:
        self.print_node("EqualsExpression", node.position, "'=='")
        with self.branch("left", False): node.left.accept(self)
        with self.branch("right", True): node.right.accept(self)

    def visit_NotEqualsExpression(self, node: NotEqualsExpression) -> None:
        self.print_node("NotEqualsExpression", node.position, "'!='")
        with self.branch("left", False): node.left.accept(self)
        with self.branch("right", True): node.right.accept(self)

    def visit_LessThanExpression(self, node: LessThanExpression) -> None:
        self.print_node("LessThanExpression", node.position, "'<'")
        with self.branch("left", False): node.left.accept(self)
        with self.branch("right", True): node.right.accept(self)

    def visit_LessThanOrEqualExpression(self, node: LessThanOrEqualExpression) -> None:
        self.print_node("LessThanOrEqualExpression", node.position, "'<='")
        with self.branch("left", False): node.left.accept(self)
        with self.branch("right", True): node.right.accept(self)

    def visit_GreaterThanExpression(self, node: GreaterThanExpression) -> None:
        self.print_node("GreaterThanExpression", node.position, "'>'")
        with self.branch("left", False): node.left.accept(self)
        with self.branch("right", True): node.right.accept(self)

    def visit_GreaterThanOrEqualExpression(self, node: GreaterThanOrEqualExpression) -> None:
        self.print_node("GreaterThanOrEqualExpression", node.position, "'>='")
        with self.branch("left", False): node.left.accept(self)
        with self.branch("right", True): node.right.accept(self)
    
    def visit_IsExpression(self, node: IsExpression) -> None:
        self.print_node("IsExpression", node.position, "'is'")
        with self.branch("left", False): node.left.accept(self)
        with self.branch("right", True): node.right.accept(self)

    def visit_AdditionExpression(self, node: AdditionExpression) -> None:
        self.print_node("AdditionExpression", node.position, "'+'")
        with self.branch("left", False): node.left.accept(self)
        with self.branch("right", True): node.right.accept(self)

    def visit_SubtractionExpression(self, node: SubtractionExpression) -> None:
        self.print_node("SubtractionExpression", node.position, "'-'")
        with self.branch("left", False): node.left.accept(self)
        with self.branch("right", True): node.right.accept(self)

    def visit_MultiplicationExpression(self, node: MultiplicationExpression) -> None:
        self.print_node("MultiplicationExpression", node.position, "'*'")
        with self.branch("left", False): node.left.accept(self)
        with self.branch("right", True): node.right.accept(self)

    def visit_DivisionExpression(self, node: DivisionExpression) -> None:
        self.print_node("DivisionExpression", node.position, "'/'")
        with self.branch("left", False): node.left.accept(self)
        with self.branch("right", True): node.right.accept(self)

    # =========================================================================
    # UNARY EXPRESSIONS
    # =========================================================================

    def visit_ArithmeticNegationExpression(self, node: ArithmeticNegationExpression) -> None:
        self.print_node("ArithmeticNegationExpression", node.position, "'-'")
        with self.branch("operand", True): node.operand.accept(self)

    def visit_LogicalNotExpression(self, node: LogicalNotExpression) -> None:
        self.print_node("LogicalNotExpression", node.position, "'!'")
        with self.branch("operand", True): node.operand.accept(self)

    def visit_CastExpression(self, node: CastExpression) -> None:
        self.print_node("CastExpression", node.position, "as")
        with self.branch("operand", False): node.operand.accept(self)
        with self.branch("target_type", True): node.target_type.accept(self)

    # =========================================================================
    # LITERALS & IDENTIFIERS
    # =========================================================================

    def visit_IntLiteralExpression(self, node: IntLiteralExpression) -> None:
        self.print_node("IntLiteralExpression", node.position, str(node.value))

    def visit_FloatLiteralExpression(self, node: FloatLiteralExpression) -> None:
        self.print_node("FloatLiteralExpression", node.position, str(node.value))

    def visit_BoolLiteralExpression(self, node: BoolLiteralExpression) -> None:
        self.print_node("BoolLiteralExpression", node.position, str(node.value).lower())

    def visit_StringLiteralExpression(self, node: StringLiteralExpression) -> None:
        self.print_node("StringLiteralExpression", node.position, f'"{node.value}"')

    def visit_IdentifierExpression(self, node: IdentifierExpression) -> None:
        self.print_node("IdentifierExpression", node.position, f"'{node.name}'")

    # =========================================================================
    # POSTFIX EXPRESSIONS
    # =========================================================================

    def visit_FunctionCallExpression(self, node: FunctionCallExpression) -> None:
        self.print_node("FunctionCallExpression", node.position, f"'{node.function_name}()'")
        for i, arg in enumerate(node.arguments):
            with self.branch("arg", i == len(node.arguments) - 1):
                arg.accept(self)

    def visit_PropertyAccessExpression(self, node: PropertyAccessExpression) -> None:
        self.print_node("PropertyAccessExpression", node.position, f".{node.property_name}")
        with self.branch("object", True):
            node.object_expr.accept(self)

    def visit_MethodCallExpression(self, node: MethodCallExpression) -> None:
        self.print_node("MethodCallExpression", node.position, f".{node.method_name}()")
        has_args = len(node.arguments) > 0
        
        with self.branch("object", not has_args):
            node.object_expr.accept(self)
            
        for i, arg in enumerate(node.arguments):
            with self.branch("arg", i == len(node.arguments) - 1):
                arg.accept(self)
