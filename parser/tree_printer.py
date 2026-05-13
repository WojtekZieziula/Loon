from parser.visitor import Visitor
from parser.syntax_tree import *

class TreePrinterVisitor(Visitor):
    def __init__(self):
        self.prefix = ""
        self.current_prefix = ""

    def print_node(self, node_name: str, pos: Position, extra: str = ""):
        pos_str = f" <line:{pos.line}, col:{pos.column}>" if pos else ""
        extra_str = f" {extra}" if extra else ""
        print(f"{self.current_prefix}{node_name}{pos_str}{extra_str}")

    def visit_children(self, children: list):
        valid_children = [c for c in children if c is not None]

        for i, child in enumerate(valid_children):
            is_last = (i == len(valid_children) - 1)
            
            old_prefix = self.prefix
            
            self.current_prefix = self.prefix + ("`- " if is_last else "|- ")
            self.prefix = self.prefix + ("   " if is_last else "|  ")
            
            self.visit(child)
            
            self.prefix = old_prefix

    def _visit_binary(self, node: Expression, node_name: str, op_symbol: str):
        self.print_node(node_name, node.position, f"'{op_symbol}'")
        self.visit_children([node.left, node.right])

    def visit_Program(self, node: Program) -> None:
        self.print_node("Program", None)
        children = list(node.enums.values()) + list(node.functions.values())
        children.sort(key=lambda decl: (decl.position.line, decl.position.column))
        self.visit_children(children)

    def visit_FunctionDeclaration(self, node: FunctionDeclaration) -> None:
        ret_type = node.return_type if node.return_type else "void"
        self.print_node("FunctionDeclaration", node.position, f"'{node.name}' -> '{ret_type}'")
        self.visit_children(node.parameters + [node.body])

    def visit_EnumDeclaration(self, node: EnumDeclaration) -> None:
        self.print_node("EnumDeclaration", node.position, f"'{node.name}'")
        self.visit_children(node.items)

    def visit_EnumItem(self, node: EnumItem) -> None:
        val_str = f" = {node.value}" if node.value is not None else ""
        self.print_node("EnumItem", node.position, f"'{node.name}'{val_str}")
        self.visit_children([])

    def visit_Parameter(self, node: Parameter) -> None:
        self.print_node("Parameter", node.position, f"'{node.name}' : '{node.type_name}'")
        self.visit_children([node.default_value])

    def visit_Block(self, node: Block) -> None:
        self.print_node("Block", node.position)
        self.visit_children(node.statements)

    def visit_ElifBlock(self, node: ElifBlock) -> None:
        self.print_node("ElifBlock", node.position)
        self.visit_children([node.condition, node.body])

    def visit_CatchBlock(self, node: CatchBlock) -> None:
        alias = f" as '{node.error_alias}'" if node.error_alias else ""
        self.print_node("CatchBlock", node.position, f"'{node.error_name}'{alias}")
        self.visit_children([node.body])

    # --- STATEMENTS ---

    def visit_IfStatement(self, node: IfStatement) -> None:
        self.print_node("IfStatement", node.position)
        children = [node.condition, node.body] + node.elif_blocks + [node.else_body]
        self.visit_children(children)

    def visit_WhileStatement(self, node: WhileStatement) -> None:
        self.print_node("WhileStatement", node.position)
        self.visit_children([node.condition, node.body])

    def visit_ForeachStatement(self, node: ForeachStatement) -> None:
        self.print_node("ForeachStatement", node.position, f"'{node.iterator_name}'")
        self.visit_children([node.collection, node.body])

    def visit_TryCatchStatement(self, node: TryCatchStatement) -> None:
        self.print_node("TryCatchStatement", node.position)
        self.visit_children([node.try_block] + node.catch_blocks)

    def visit_ReturnStatement(self, node: ReturnStatement) -> None:
        self.print_node("ReturnStatement", node.position)
        self.visit_children([node.expression])

    def visit_BreakStatement(self, node: BreakStatement) -> None:
        self.print_node("BreakStatement", node.position)

    def visit_ContinueStatement(self, node: ContinueStatement) -> None:
        self.print_node("ContinueStatement", node.position)

    def visit_ExpressionStatement(self, node: ExpressionStatement) -> None:
        self.print_node("ExpressionStatement", node.position)
        self.visit_children([node.expression])

    # --- WYRAŻENIA BINARNE I PRZYPISANIA ---

    def visit_AssignmentExpression(self, node: AssignmentExpression): self._visit_binary(node, "AssignmentExpression", "=")
    def visit_AddAssignmentExpression(self, node: AddAssignmentExpression): self._visit_binary(node, "AddAssignmentExpression", "+=")
    def visit_SubtractAssignmentExpression(self, node: SubtractAssignmentExpression): self._visit_binary(node, "SubtractAssignmentExpression", "-=")
    def visit_MultiplyAssignmentExpression(self, node: MultiplyAssignmentExpression): self._visit_binary(node, "MultiplyAssignmentExpression", "*=")
    def visit_DivideAssignmentExpression(self, node: DivideAssignmentExpression): self._visit_binary(node, "DivideAssignmentExpression", "/=")

    def visit_OrExpression(self, node: OrExpression): self._visit_binary(node, "OrExpression", "or")
    def visit_AndExpression(self, node: AndExpression): self._visit_binary(node, "AndExpression", "and")
    def visit_EqualsExpression(self, node: EqualsExpression): self._visit_binary(node, "EqualsExpression", "==")
    def visit_NotEqualsExpression(self, node: NotEqualsExpression): self._visit_binary(node, "NotEqualsExpression", "!=")
    def visit_LessThanExpression(self, node: LessThanExpression): self._visit_binary(node, "LessThanExpression", "<")
    def visit_LessThanOrEqualExpression(self, node: LessThanOrEqualExpression): self._visit_binary(node, "LessThanOrEqualExpression", "<=")
    def visit_GreaterThanExpression(self, node: GreaterThanExpression): self._visit_binary(node, "GreaterThanExpression", ">")
    def visit_GreaterThanOrEqualExpression(self, node: GreaterThanOrEqualExpression): self._visit_binary(node, "GreaterThanOrEqualExpression", ">=")
    def visit_IsExpression(self, node: IsExpression): self._visit_binary(node, "IsExpression", "is")

    def visit_AdditionExpression(self, node: AdditionExpression): self._visit_binary(node, "AdditionExpression", "+")
    def visit_SubtractionExpression(self, node: SubtractionExpression): self._visit_binary(node, "SubtractionExpression", "-")
    def visit_MultiplicationExpression(self, node: MultiplicationExpression): self._visit_binary(node, "MultiplicationExpression", "*")
    def visit_DivisionExpression(self, node: DivisionExpression): self._visit_binary(node, "DivisionExpression", "/")

    # --- UNARY & LITERALS ---

    def visit_ArithmeticNegationExpression(self, node: ArithmeticNegationExpression) -> None:
        self.print_node("ArithmeticNegationExpression", node.position, "'-'")
        self.visit_children([node.operand])

    def visit_LogicalNotExpression(self, node: LogicalNotExpression) -> None:
        self.print_node("LogicalNotExpression", node.position, "'!'")
        self.visit_children([node.operand])

    def visit_IntLiteralExpression(self, node: IntLiteralExpression) -> None:
        self.print_node("IntLiteralExpression", node.position, str(node.value))

    def visit_FloatLiteralExpression(self, node: FloatLiteralExpression) -> None:
        self.print_node("FloatLiteralExpression", node.position, str(node.value))

    def visit_BoolLiteralExpression(self, node: BoolLiteralExpression) -> None:
        self.print_node("BoolLiteralExpression", node.position, str(node.value).lower())

    def visit_StringLiteralExpression(self, node: StringLiteralExpression) -> None:
        self.print_node("StringLiteralExpression", node.position, f'"{node.value}"')

    # --- INNE WYRAŻENIA ---

    def visit_CastExpression(self, node: CastExpression) -> None:
        self.print_node("CastExpression", node.position, f"as '{node.target_type}'")
        self.visit_children([node.operand])

    def visit_IdentifierExpression(self, node: IdentifierExpression) -> None:
        self.print_node("IdentifierExpression", node.position, f"'{node.name}'")

    def visit_FunctionCallExpression(self, node: FunctionCallExpression) -> None:
        self.print_node("FunctionCallExpression", node.position)
        self.visit_children([node.callee] + node.arguments)

    def visit_PropertyAccessExpression(self, node: PropertyAccessExpression) -> None:
        self.print_node("PropertyAccessExpression", node.position, f".{node.property_name}")
        self.visit_children([node.object_expr])

    def visit_MethodCallExpression(self, node: MethodCallExpression) -> None:
        self.print_node("MethodCallExpression", node.position, f".{node.method_name}()")
        self.visit_children([node.object_expr] + node.arguments)

    def visit_TypeInstantiationExpression(self, node: TypeInstantiationExpression) -> None:
        self.print_node("TypeInstantiationExpression", node.position, f"'{node.type_keyword}'")
        self.visit_children(node.arguments)

