from parser.visitor import Visitor
from parser.syntax_tree import *

class TreePrinterVisitor(Visitor):
    def __init__(self):
        self.prefix = ""
        self.current_prefix = ""
        self.current_label = ""

    def print_node(self, node_name: str, pos: Position, extra: str = ""):
        pos_str = f" <line:{pos.line}, col:{pos.column}>" if pos else ""
        extra_str = f" {extra}" if extra else ""
        label_str = f"{self.current_label}: " if self.current_label else ""
        
        print(f"{self.current_prefix}{label_str}{node_name}{pos_str}{extra_str}")
        self.current_label = ""

    def visit_children(self, labeled_children: list[tuple[str, Any]]):
        valid_children = [(label, c) for label, c in labeled_children if c is not None]

        for i, (label, child) in enumerate(valid_children):
            is_last = (i == len(valid_children) - 1)
            
            old_prefix = self.prefix
            
            self.current_prefix = self.prefix + ("`- " if is_last else "|- ")
            self.prefix = self.prefix + ("   " if is_last else "|  ")
            
            self.current_label = label
            self.visit(child)
            
            self.prefix = old_prefix

    def _visit_binary(self, node: Expression, node_name: str, op_symbol: str):
        self.print_node(node_name, node.position, f"'{op_symbol}'")
        self.visit_children([
            ("left", node.left), 
            ("right", node.right)
        ])

    # =========================================================================
    # CORE STRUCTURES
    # =========================================================================

    def visit_Program(self, node: Program) -> None:
        self.print_node("Program", None)
        children = [("enum", e) for e in node.enums.values()]
        children.extend([("function", f) for f in node.functions.values()])
        self.visit_children(children)

    def visit_FunctionDeclaration(self, node: FunctionDeclaration) -> None:
        ret_val = node.return_type.value if hasattr(node.return_type, 'value') else node.return_type
        ret_type = ret_val if ret_val else "void"
        self.print_node("FunctionDeclaration", node.position, f"'{node.name}' -> '{ret_type}'")
        
        children = [("parameter", p) for p in node.parameters]
        children.append(("body", node.body))
        self.visit_children(children)

    def visit_EnumDeclaration(self, node: EnumDeclaration) -> None:
        self.print_node("EnumDeclaration", node.position, f"'{node.name}'")
        self.visit_children([("item", item) for item in node.items])

    def visit_EnumItem(self, node: EnumItem) -> None:
        val_str = f" = {node.value}" if node.value is not None else ""
        self.print_node("EnumItem", node.position, f"'{node.name}'{val_str}")

    def visit_Parameter(self, node: Parameter) -> None:
        t_name = node.type_name.value if hasattr(node.type_name, 'value') else node.type_name
        self.print_node("Parameter", node.position, f"'{node.name}' : '{t_name}'")
        if node.default_value:
            self.visit_children([("default_value", node.default_value)])

    def visit_Block(self, node: Block) -> None:
        self.print_node("Block", node.position)
        self.visit_children([("statement", stmt) for stmt in node.statements])

    # =========================================================================
    # STATEMENTS
    # =========================================================================

    def visit_IfStatement(self, node: IfStatement) -> None:
        self.print_node("IfStatement", node.position)
        children = [("condition", node.condition), ("body", node.body)]
        children.extend([("elif_block", elif_b) for elif_b in node.elif_blocks])
        if node.else_body:
            children.append(("else_body", node.else_body))
        self.visit_children(children)

    def visit_ElifBlock(self, node: ElifBlock) -> None:
        self.print_node("ElifBlock", node.position)
        self.visit_children([("condition", node.condition), ("body", node.body)])

    def visit_WhileStatement(self, node: WhileStatement) -> None:
        self.print_node("WhileStatement", node.position)
        self.visit_children([("condition", node.condition), ("body", node.body)])

    def visit_ForeachStatement(self, node: ForeachStatement) -> None:
        self.print_node("ForeachStatement", node.position, f"iterator: '{node.iterator_name}'")
        self.visit_children([("collection", node.collection), ("body", node.body)])

    def visit_TryCatchStatement(self, node: TryCatchStatement) -> None:
        self.print_node("TryCatchStatement", node.position)
        children = [("try_block", node.try_block)]
        children.extend([("catch_block", c) for c in node.catch_blocks])
        self.visit_children(children)

    def visit_CatchBlock(self, node: CatchBlock) -> None:
        alias_str = f" as '{node.error_alias}'" if node.error_alias else ""
        self.print_node("CatchBlock", node.position, f"'{node.error_name}'{alias_str}")
        self.visit_children([("body", node.body)])

    def visit_ReturnStatement(self, node: ReturnStatement) -> None:
        self.print_node("ReturnStatement", node.position)
        if node.expression:
            self.visit_children([("expression", node.expression)])

    def visit_ExpressionStatement(self, node: ExpressionStatement) -> None:
        self.print_node("ExpressionStatement", node.position)
        self.visit_children([("expression", node.expression)])

    def visit_BreakStatement(self, node: BreakStatement) -> None:
        self.print_node("BreakStatement", node.position)

    def visit_ContinueStatement(self, node: ContinueStatement) -> None:
        self.print_node("ContinueStatement", node.position)

    # =========================================================================
    # BINARY & ASSIGNMENT EXPRESSIONS
    # =========================================================================

    def visit_AssignmentExpression(self, node: AssignmentExpression) -> None: self._visit_binary(node, "AssignmentExpression", "=")
    def visit_AddAssignmentExpression(self, node: AddAssignmentExpression) -> None: self._visit_binary(node, "AddAssignmentExpression", "+=")
    def visit_SubtractAssignmentExpression(self, node: SubtractAssignmentExpression) -> None: self._visit_binary(node, "SubtractAssignmentExpression", "-=")
    def visit_MultiplyAssignmentExpression(self, node: MultiplyAssignmentExpression) -> None: self._visit_binary(node, "MultiplyAssignmentExpression", "*=")
    def visit_DivideAssignmentExpression(self, node: DivideAssignmentExpression) -> None: self._visit_binary(node, "DivideAssignmentExpression", "/=")

    def visit_OrExpression(self, node: OrExpression) -> None: self._visit_binary(node, "OrExpression", "or")
    def visit_AndExpression(self, node: AndExpression) -> None: self._visit_binary(node, "AndExpression", "and")

    def visit_EqualsExpression(self, node: EqualsExpression) -> None: self._visit_binary(node, "EqualsExpression", "==")
    def visit_NotEqualsExpression(self, node: NotEqualsExpression) -> None: self._visit_binary(node, "NotEqualsExpression", "!=")
    def visit_LessThanExpression(self, node: LessThanExpression) -> None: self._visit_binary(node, "LessThanExpression", "<")
    def visit_LessThanOrEqualExpression(self, node: LessThanOrEqualExpression) -> None: self._visit_binary(node, "LessThanOrEqualExpression", "<=")
    def visit_GreaterThanExpression(self, node: GreaterThanExpression) -> None: self._visit_binary(node, "GreaterThanExpression", ">")
    def visit_GreaterThanOrEqualExpression(self, node: GreaterThanOrEqualExpression) -> None: self._visit_binary(node, "GreaterThanOrEqualExpression", ">=")
    
    def visit_IsExpression(self, node: IsExpression) -> None: self._visit_binary(node, "IsExpression", "is")

    def visit_AdditionExpression(self, node: AdditionExpression) -> None: self._visit_binary(node, "AdditionExpression", "+")
    def visit_SubtractionExpression(self, node: SubtractionExpression) -> None: self._visit_binary(node, "SubtractionExpression", "-")
    def visit_MultiplicationExpression(self, node: MultiplicationExpression) -> None: self._visit_binary(node, "MultiplicationExpression", "*")
    def visit_DivisionExpression(self, node: DivisionExpression) -> None: self._visit_binary(node, "DivisionExpression", "/")

    # =========================================================================
    # UNARY EXPRESSIONS
    # =========================================================================

    def visit_ArithmeticNegationExpression(self, node: ArithmeticNegationExpression) -> None:
        self.print_node("ArithmeticNegationExpression", node.position, "'-'")
        self.visit_children([("operand", node.operand)])

    def visit_LogicalNotExpression(self, node: LogicalNotExpression) -> None:
        self.print_node("LogicalNotExpression", node.position, "'!'")
        self.visit_children([("operand", node.operand)])

    def visit_CastExpression(self, node: CastExpression) -> None:
        t_name = node.target_type.value if hasattr(node.target_type, 'value') else node.target_type
        self.print_node("CastExpression", node.position, f"as '{t_name}'")
        self.visit_children([("operand", node.operand)])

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
        self.print_node("FunctionCallExpression", node.position)
        children = [("callee", node.callee)]
        children.extend([("arg", arg) for arg in node.arguments])
        self.visit_children(children)

    def visit_PropertyAccessExpression(self, node: PropertyAccessExpression) -> None:
        self.print_node("PropertyAccessExpression", node.position, f".{node.property_name}")
        self.visit_children([("object", node.object_expr)])

    def visit_MethodCallExpression(self, node: MethodCallExpression) -> None:
        self.print_node("MethodCallExpression", node.position, f".{node.method_name}()")
        children = [("object", node.object_expr)]
        children.extend([("arg", arg) for arg in node.arguments])
        self.visit_children(children)

    def visit_TypeInstantiationExpression(self, node: TypeInstantiationExpression) -> None:
        t_name = node.type_keyword.value if hasattr(node.type_keyword, 'value') else node.type_keyword
        self.print_node("TypeInstantiationExpression", node.position, f"'{t_name}'")
        self.visit_children([("arg", arg) for arg in node.arguments])