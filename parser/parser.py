from lexer.lexer import Lexer
from lexer.tokens import Token, TokenType
from parser.error_handler import ErrorHandler
from parser.syntax_tree import *

TYPE_KEYWORD_TOKENS = {
    TokenType.INT, TokenType.FLOAT, TokenType.BOOL, TokenType.STRING, 
    TokenType.FILE, TokenType.DIRECTORY, TokenType.FILESET, TokenType.ERROR
}

ASSIGNMENT_NODES = {
    TokenType.ASSIGN: AssignmentExpression,
    TokenType.PLUS_ASSIGN: AddAssignmentExpression,
    TokenType.MINUS_ASSIGN: SubtractAssignmentExpression,
    TokenType.MUL_ASSIGN: MultiplyAssignmentExpression,
    TokenType.DIV_ASSIGN: DivideAssignmentExpression
}

EQUALITY_NODES = {
    TokenType.EQ: EqualsExpression,
    TokenType.NEQ: NotEqualsExpression
}

RELATIONAL_NODES = {
    TokenType.LESS: LessThanExpression,
    TokenType.LESS_EQ: LessThanOrEqualExpression,
    TokenType.GREATER: GreaterThanExpression,
    TokenType.GREATER_EQ: GreaterThanOrEqualExpression
}

ADDITIVE_NODES = {
    TokenType.PLUS: AdditionExpression,
    TokenType.MINUS: SubtractionExpression
}

MULTIPLICATIVE_NODES = {
    TokenType.MUL: MultiplicationExpression,
    TokenType.DIV: DivisionExpression
}

UNARY_NODES = {
    TokenType.MINUS: ArithmeticNegationExpression,
    TokenType.NOT: LogicalNotExpression
}

LITERAL_NODES = {
    TokenType.INT_LITERAL: IntLiteralExpression,
    TokenType.FLOAT_LITERAL: FloatLiteralExpression,
    TokenType.STRING_LITERAL: StringLiteralExpression,
    TokenType.TRUE: BoolLiteralExpression,
    TokenType.FALSE: BoolLiteralExpression
}

class Parser:
    def __init__(self, lexer: Lexer, error_handler: ErrorHandler) -> None:
        self._lexer = lexer
        self._error_handler = error_handler
        self._current_token: Token = None
        self.next_token()

    def next_token(self):
        self._current_token = self._lexer.get_next_token()
        while self._current_token.type == TokenType.COMMENT:
            self._current_token = self._lexer.get_next_token()

    def parse_program(self) -> Program:
        """program = { global_declaration } ;"""

        functions: Dict[str, FunctionDeclaration] = {}
        enums: Dict[str, EnumDeclaration] = {}

        while self._try_parse_global_declaration(functions, enums):
            pass

        if self._current_token.type != TokenType.EOF:
            self._report_error(f"Global declaration (function or enum) expected, but got '{self._current_token.value}'.")
            raise Exception("Compilation aborted due to syntax errors.")
        
        return Program(functions=functions, enums=enums)

    def _get_pos(self) -> Position:
        return Position(
            line=self._current_token.line,
            column=self._current_token.column
        )

    def _report_error(self, error_msg: str) -> None:
        self._error_handler.report_syntax_error(self._current_token, error_msg)

    def _abort_if_error_limit_reached(self) -> None:
        if self._error_handler.should_abort():
            raise Exception("Compilation aborted due to syntax errors.")

    def _require_token(self, expected_type: TokenType, error_msg: str) -> Any:
        if self._current_token.type != expected_type:
            self._report_error(error_msg)
            raise Exception("Compilation aborted due to syntax errors.")

        value = self._current_token.value
        self.next_token()
        
        return value

    def _require_node(self, parsed_node: SyntaxNode, error_msg: str) -> SyntaxNode:
        if not parsed_node:
            self._report_error(error_msg)
            raise Exception("Compilation aborted due to syntax errors.")
            
        return parsed_node

    def _match_token(self, expected_type: TokenType) -> bool:
        if self._current_token.type == expected_type:
            self.next_token()
            return True
        return False

    def _parse_comma_separated(self, parse_function, error_msg: str) -> list:
        """{ ",", item }"""
        items = []

        while self._match_token(TokenType.COMMA):
            item = self._require_node(parse_function(), error_msg)
            items.append(item)
            
        return items

    def _try_parse_global_declaration(self, functions: Dict[str, FunctionDeclaration], enums: Dict[str, EnumDeclaration]) -> FunctionDeclaration | EnumDeclaration | None:
        """global_declaration = function_def | enum_def ;"""

        if global_declaration := self._try_parse_enum_def():
            target_dict = enums
        elif global_declaration := self._try_parse_function_def():
            target_dict = functions
        else:
            return None
        
        declaration_name = global_declaration.name
        if declaration_name in functions or declaration_name in enums:
            self._report_error(f"Redefinition of identifier '{declaration_name}'.")
            self._abort_if_error_limit_reached()
        else:
            target_dict[declaration_name] = global_declaration

        return global_declaration

    def _try_parse_enum_def(self) -> EnumDeclaration | None:
        """enum_def = "enum", identifier, "{", enum_item, { ",", enum_item }, "}" ;"""
        
        # enum
        if self._current_token.type != TokenType.ENUM:
            return None

        start_pos = self._get_pos()
        self.next_token()

        # identifier
        name = self._require_token(TokenType.IDENTIFIER, "Expected enum name after 'enum' keyword.")

        # '{'
        self._require_token(TokenType.LBRACE, f"Expected '{{' after enum name '{name}'.")

        # enum_item
        first_item = self._require_node(
            self._try_parse_enum_item(), 
            "Enum must contain at least one item."
        )
        
        # { ",", enum_item }
        items = [first_item]

        items.extend(self._parse_comma_separated(
            self._try_parse_enum_item, 
            "Expected enum item after ','."
        ))

        # '}'
        self._require_token(TokenType.RBRACE, "Expected '}' at the end of enum definition.")

        return EnumDeclaration(
            position=start_pos,
            name=name,
            items=items
        )

    def _try_parse_enum_item(self) -> EnumItem | None:
        """enum_item = identifier, [ "=", [ "-" ], int_literal ] ;"""
        if self._current_token.type != TokenType.IDENTIFIER:
            return None
        
        start_pos = self._get_pos()
        item_name = self._current_token.value
        self.next_token()

        item_value = None

        if self._match_token(TokenType.ASSIGN):
            # [ "-" ]
            is_negative = self._match_token(TokenType.MINUS)

            # int_literal
            int_value = self._require_token(TokenType.INT_LITERAL, "Enum item value must be an integer literal.")
            item_value = -int_value if is_negative else int_value

        return EnumItem(
            position=start_pos,
            name=item_name,
            value=item_value
        )

    def _try_parse_function_def(self) -> FunctionDeclaration | None:
        """function_def = identifier, "(", [ parameters ], ")", [ type ], block ;"""
        if self._current_token.type != TokenType.IDENTIFIER:
            return None
    
        start_pos = self._get_pos()
        # identifier
        name = self._require_token(TokenType.IDENTIFIER, "Expected function name.")
        # '('
        self._require_token(TokenType.LPAREN, f"Expected '(' after function name '{name}'.")
        # [ parameters ]
        parameters = self._try_parse_parameters()
        # ')'
        self._require_token(TokenType.RPAREN, "Expected ')' after parameters.")
        # [ type ]
        return_type = self._try_parse_type()
        # block
        body = self._require_node(
            self._try_parse_block(),
            f"Expected '{{' to start body of function '{name}'."
        )

        return FunctionDeclaration(
            position=start_pos,
            name=name,
            return_type=return_type,
            parameters=parameters,
            body=body
        )

    def _try_parse_parameters(self) -> List[Parameter]:
        """parameters = parameter, { ",", parameter } ;"""
        first_param = self._try_parse_single_parameter()
        if not first_param:
            return []
        
        params = [first_param]
        params.extend(self._parse_comma_separated(
            self._try_parse_single_parameter,
            "Expected parameter after ','."
        ))
        
        return params

    def _try_parse_single_parameter(self) -> Parameter | None:
        """parameter = type, identifier, [ "=", expression ] ;"""
        start_pos = self._get_pos()

        param_type = self._try_parse_type()
        if not param_type:
            return None
        
        param_name = self._require_token(TokenType.IDENTIFIER, "Expected parameter name.")

        default_val = None
        # [ "=", expression ]
        if self._match_token(TokenType.ASSIGN):
            default_val = self._require_node(
                self._try_parse_expression(),
                "Expected expression after '=' for default parameter value."
            )

        return Parameter(
            position=start_pos,
            type_name=param_type,
            name=param_name,
            default_value=default_val
        )

    def _try_parse_type(self) -> str | None:
        """type = type_keyword | identifier ;"""
        if self._current_token.type in TYPE_KEYWORD_TOKENS or self._current_token.type == TokenType.IDENTIFIER:
            # obiekt reprezentujacy typ albo bazowy enumerator albo obiekt reprezentujacy enuma
            type_name = self._current_token.value
            self.next_token()
            return type_name
        
        return None

    def _try_parse_block(self) -> Block | None:
        """block = "{", { statement }, "}" ;"""
        if self._current_token.type != TokenType.LBRACE:
            return None

        start_pos = self._get_pos()
        self.next_token() # '{'
        
        statements = []
        while statement := self._try_parse_statement():
            statements.append(statement)

        self._require_token(TokenType.RBRACE, "Expected '}' at the end of block.")

        return Block(
            position=start_pos,
            statements=statements
        )

    def _try_parse_statement(self) -> Statement | None:
        """
        statement = block | if_stmt | while_stmt | foreach_stmt | try_catch_stmt | 
                    return_stmt | break_stmt | continue_stmt | expression_stmt | enum_def ;
        """
        statement_parsers = (
            self._try_parse_block,
            self._try_parse_if_stmt,
            self._try_parse_while_stmt,
            self._try_parse_foreach_stmt,
            self._try_parse_try_catch_stmt,
            self._try_parse_return_stmt,
            self._try_parse_break_stmt,
            self._try_parse_continue_stmt,
            self._try_parse_enum_def,
            self._try_parse_expression_stmt
        )
        for try_parse_statement in statement_parsers:
            if stmt := try_parse_statement():
                return stmt
        return None
    
    def _try_parse_if_stmt(self) -> IfStatement | None:
        """
        if_stmt = "if", "(", expression, ")", block, 
                  { "elif", "(", expression, ")", block }, 
                  [ "else", block ] ;
        """
        if self._current_token.type != TokenType.IF:
            return None
        
        start_pos = self._get_pos()
        self.next_token() # 'if'

        # '(', expression, ')'
        condition = self._parse_parenthesized_expression("'if' condition")
        # block
        body = self._require_node(
            self._try_parse_block(),
            "Expected block '{ ... }' after 'if' condition."
        )
        # { "elif", "(", expression, ")", block }
        elif_blocks = []
        while self._current_token.type == TokenType.ELIF:
            elif_pos = self._get_pos()
            self.next_token()
            
            elif_cond = self._parse_parenthesized_expression("'elif' condition")
            
            elif_body = self._require_node(
                self._try_parse_block(),
                "Expected block '{ ... }' after 'elif' condition."
            )
                
            elif_blocks.append(ElifBlock(
                position=elif_pos,
                condition=elif_cond,
                body=elif_body
            ))

        # [ "else", block ]
        else_body = None
        
        if self._match_token(TokenType.ELSE):
            else_body = self._require_node(
                self._try_parse_block(),
                "Expected block '{ ... }' after 'else'."
            )

        return IfStatement(
            position=start_pos,
            condition=condition,
            body=body,
            elif_blocks=elif_blocks,
            else_body=else_body
        )

    def _parse_parenthesized_expression(self, context_name: str) -> Expression:
        self._require_token(TokenType.LPAREN, f"Expected '(' before {context_name}.")
        expr = self._require_node(
            self._try_parse_expression(),
            f"Expected expression for {context_name}."
        )
        self._require_token(TokenType.RPAREN, f"Expected ')' after {context_name}.")
        return expr

    def _try_parse_while_stmt(self) -> WhileStatement | None:
        """while_stmt = "while", "(", expression, ")", block ;"""
        if self._current_token.type != TokenType.WHILE:
            return None
            
        start_pos = self._get_pos()
        self.next_token() # 'while'

        condition = self._parse_parenthesized_expression("'while' condition")

        body = self._require_node(
            self._try_parse_block(),
            "Expected block '{ ... }' after 'while' condition."
        )

        return WhileStatement(
            position=start_pos,
            condition=condition,
            body=body
        )

    def _try_parse_foreach_stmt(self) -> ForeachStatement | None:
        """foreach_stmt = "foreach", identifier, "in", expression, block ;"""
        if self._current_token.type != TokenType.FOREACH:
            return None
        
        start_pos = self._get_pos()
        self.next_token() # 'foreach'
        # identifier
        iterator_name = self._require_token(TokenType.IDENTIFIER, "Expected iterator variable name after 'foreach'.")
        # 'in'
        self._require_token(TokenType.IN, f"Expected 'in' after iterator name '{iterator_name}'.")
        # expression
        collection = self._require_node(
            self._try_parse_expression(),
            "Expected expression for collection after 'in'."
        )
        # block
        body = self._require_node(
            self._try_parse_block(),
            "Expected block '{ ... }' for 'foreach' loop body."
        )
            
        return ForeachStatement(
            position=start_pos,
            iterator_name=iterator_name,
            collection=collection,
            body=body
        )

    def _try_parse_try_catch_stmt(self) -> TryCatchStatement | None:
        """try_catch_stmt = "try", block, catch_block, { catch_block } ;"""
        if self._current_token.type != TokenType.TRY:
            return None
            
        start_pos = self._get_pos()
        self.next_token() # 'try'
        
        try_block = self._require_node(
            self._try_parse_block(),
            "Expected block '{ ... }' after 'try' keyword."
        )
            
        first_catch = self._require_node(
            self._try_parse_catch_block(),
            "Expected at least one 'catch' block after 'try' block."
        )
            
        catch_blocks = [first_catch]
        
        while next_catch := self._try_parse_catch_block():
            catch_blocks.append(next_catch)
                
        return TryCatchStatement(
            position=start_pos,
            try_block=try_block,
            catch_blocks=catch_blocks
        )

    def _try_parse_catch_block(self) -> CatchBlock | None:
        """catch_block = "catch", "(", identifier, [ "==", identifier ], ")", block ;"""
        if self._current_token.type != TokenType.CATCH:
            return None
            
        start_pos = self._get_pos()
        self.next_token() # 'catch'
        # '('
        self._require_token(TokenType.LPAREN, "Expected '(' after 'catch'.")
        # identifier
        error_name = self._require_token(TokenType.IDENTIFIER, "Expected error variable name inside 'catch' condition.")
        # [ "==", identifier ]
        error_alias = None
        if self._match_token(TokenType.EQ): 
            error_alias = self._require_token(TokenType.IDENTIFIER, "Expected error type identifier after '=='.")
        # ')'
        self._require_token(TokenType.RPAREN, "Expected ')' after 'catch' condition.")
        
        # block
        body = self._require_node(
            self._try_parse_block(),
            "Expected block '{ ... }' after 'catch' condition."
        )
            
        return CatchBlock(
            position=start_pos,
            error_name=error_name,
            error_alias=error_alias,
            body=body
        )

    def _try_parse_return_stmt(self) -> ReturnStatement | None:
        """return_stmt = "return", [ expression ], ";" ;"""
        
        if self._current_token.type != TokenType.RETURN:
            return None
            
        start_pos = self._get_pos()
        self.next_token() # 'return'
        expr = self._try_parse_expression() 
        self._require_token(TokenType.SEMICOLON, "Expected ';' after return statement.")
        
        return ReturnStatement(
            position=start_pos, 
            expression=expr
        )

    def _try_parse_break_stmt(self) -> BreakStatement | None:
        """break_stmt = "break", ";" ;"""
        
        if self._current_token.type != TokenType.BREAK:
            return None
            
        start_pos = self._get_pos()
        self.next_token() # 'break'
        self._require_token(TokenType.SEMICOLON, "Expected ';' after 'break' statement.")
        
        return BreakStatement(position=start_pos)

    def _try_parse_continue_stmt(self) -> ContinueStatement | None:
        """continue_stmt = "continue", ";" ;"""
        
        if self._current_token.type != TokenType.CONTINUE:
            return None
            
        start_pos = self._get_pos()
        self.next_token() # 'continue'
        self._require_token(TokenType.SEMICOLON, "Expected ';' after 'continue' statement.")
        
        return ContinueStatement(position=start_pos)

    def _try_parse_expression_stmt(self) -> ExpressionStatement | None:
        """expression_stmt = expression, ";" ;"""
        start_pos = self._get_pos()
        expr = self._try_parse_expression()

        if not expr:
            return None            
        self._require_token(TokenType.SEMICOLON, "Expected ';' after expression.")

        return ExpressionStatement(
            position=start_pos,
            expression=expr
        )

    def _try_parse_expression(self) -> Expression | None:
        """expression = assignment ;"""
        return self._try_parse_assignment()
    
    def _parse_binary_once(self, parse_next_level, node_dict: dict) -> Expression | None:
        """left, [ op, left ]"""
        left = parse_next_level()
        if not left:
            return None

        NodeClass = node_dict.get(self._current_token.type)
        if NodeClass:
            op_str = self._current_token.value
            op_pos = self._get_pos()
            self.next_token()
            
            right = self._require_node(
                parse_next_level(),
                f"Expected expression after '{op_str}'."
            )
                
            return NodeClass(op_pos, left, right)

        return left
    
    def _parse_binary_loop(self, parse_next_level, node_dict: dict) -> Expression | None:
        """left, { op, left }"""
        left = parse_next_level()
        if not left:
            return None

        while NodeClass := node_dict.get(self._current_token.type):
            op_str = self._current_token.value
            op_pos = self._get_pos()
            self.next_token()
            
            right = self._require_node(
                parse_next_level(),
                f"Expected expression after '{op_str}'."
            )
                
            left = NodeClass(op_pos, left, right)

        return left

    def _try_parse_assignment(self) -> Expression | None:
        """assignment = logic_or, [ assignment_op, logic_or ] ;"""
        return self._parse_binary_once(self._try_parse_logic_or, ASSIGNMENT_NODES)

    def _try_parse_logic_or(self) -> Expression | None:
        """logic_or = logic_and, { "or", logic_and } ;"""
        return self._parse_binary_loop(self._try_parse_logic_and, {TokenType.OR: OrExpression})

    def _try_parse_logic_and(self) -> Expression | None:
        """logic_and = equality, { "and", equality } ;"""
        return self._parse_binary_loop(self._try_parse_equality, {TokenType.AND: AndExpression})

    def _try_parse_equality(self) -> Expression | None:
        """equality = relational, [ ("==" | "!="), relational ] ;"""
        return self._parse_binary_once(self._try_parse_relational, EQUALITY_NODES)

    def _try_parse_relational(self) -> Expression | None:
        """relational = additive, [ ( ("<" | "<=" | ">" | ">="), additive ) | ( "is", type ) ] ;"""
        left = self._try_parse_additive()
        if not left:
            return None

        # is
        if self._current_token.type == TokenType.IS:
            op_pos = self._get_pos()
            self.next_token() # 'is'            
            target_type = self._try_parse_type()
            if not target_type:
                self._report_error("Expected type after 'is' operator.")
                raise Exception("Compilation aborted due to syntax errors.")
            right_expr = IdentifierExpression(self._get_pos(), target_type)
            return IsExpression(op_pos, left, right_expr)

        # relational operators
        NodeClass = RELATIONAL_NODES.get(self._current_token.type)
        if NodeClass:
            op_str = self._current_token.value
            op_pos = self._get_pos()
            self.next_token()
            
            right = self._require_node(
                self._try_parse_additive(),
                f"Expected expression after '{op_str}'."
            )
                
            return NodeClass(op_pos, left, right)

        return left
    
    def _try_parse_additive(self) -> Expression | None:
        """additive = multiplicative, { ("+" | "-"), multiplicative } ;"""
        return self._parse_binary_loop(self._try_parse_multiplicative, ADDITIVE_NODES)

    def _try_parse_multiplicative(self) -> Expression | None:
        """multiplicative = unary, { ("*" | "/"), unary } ;"""
        return self._parse_binary_loop(self._try_parse_unary, MULTIPLICATIVE_NODES)

    def _try_parse_unary(self) -> Expression | None:
        """unary = [ "-" | "!" ], cast ;"""
        NodeClass = UNARY_NODES.get(self._current_token.type)
        
        if NodeClass:
            op_str = self._current_token.value
            op_pos = self._get_pos()
            self.next_token()
            
            operand = self._require_node(
                self._try_parse_cast(),
                f"Expected expression after '{op_str}'."
            )
                
            return NodeClass(op_pos, operand)

        return self._try_parse_cast()

    def _try_parse_cast(self) -> Expression | None:
        """cast = postfix, { "as", type } ;"""
        left = self._try_parse_postfix()
        if not left:
            return None

        while self._current_token.type == TokenType.AS:
            op_pos = self._get_pos()
            self.next_token()
            
            target_type = self._try_parse_type()
            if not target_type:
                self._report_error("Expected type after 'as'.")
                raise Exception("Compilation aborted due to syntax errors.")
                
            left = CastExpression(op_pos, left, target_type)

        return left

    def _try_parse_postfix(self) -> Expression | None:
        """postfix = base_expr, { ".", identifier, [ "(", [ arguments ], ")" ] } ;"""
        # base_expr
        expr = self._try_parse_base_expr() 
        if not expr:
            return None

        # { ".", identifier, [ "(", [ arguments ], ")" ] }
        while self._current_token.type == TokenType.DOT:
            dot_pos = self._get_pos()
            self.next_token()

            prop_name = self._require_token(TokenType.IDENTIFIER, "Expected property or method name after '.'.")
            
            if self._match_token(TokenType.LPAREN):
                args = self._try_parse_arguments()
                self._require_token(TokenType.RPAREN, f"Expected ')' after method '{prop_name}' arguments.")
                expr = MethodCallExpression(dot_pos, expr, prop_name, args)
            else:
                expr = PropertyAccessExpression(dot_pos, expr, prop_name)

        return expr

    def _try_parse_base_expr(self) -> Expression | None:
        """
        base_expr = literal 
                  | "(", expression, ")" 
                  | type_instantiation 
                  | identifier, [ "(", [ arguments ], ")" ] ;
        """
        return (
            self._try_parse_literal() or
            self._try_parse_parenthesized_expression() or
            # to sie zredukuje
            self._try_parse_type_instantiation() or
            self._try_parse_identifier_or_call()
        )
    
    def _try_parse_parenthesized_expression(self) -> Expression | None:
        """ "(", expression, ")" """
        
        if not self._match_token(TokenType.LPAREN):
            return None
        expr = self._require_node(
            self._try_parse_expression(),
            "Expected expression inside parentheses."
        )
        self._require_token(TokenType.RPAREN, "Expected ')' after expression.")
        
        return expr

    def _try_parse_identifier_or_call(self) -> Expression | None:
        """ identifier, [ "(", [ arguments ], ")" ] """
        if self._current_token.type != TokenType.IDENTIFIER:
            return None
            
        start_pos = self._get_pos()
        name = self._current_token.value
        self.next_token()
        
        expr = IdentifierExpression(start_pos, name)

        if self._current_token.type == TokenType.LPAREN:
            call_pos = self._get_pos()
            self.next_token() # '('
            
            args = self._try_parse_arguments()
            self._require_token(TokenType.RPAREN, f"Expected ')' after arguments for function '{name}'.")
            
            # dac tutaj nazwe funkcji zamiast obiektu id expression
            return FunctionCallExpression(call_pos, expr, args)
            
        # tutaj tworzyc id expression
        return expr

    def _try_parse_type_instantiation(self) -> Expression | None:
        """type_instantiation = type_keyword, "(", [ arguments ], ")" ;"""
        token = self._current_token
        
        if token.type not in TYPE_KEYWORD_TOKENS:
            return None
            
        start_pos = self._get_pos()
        type_name = token.value
        self.next_token()
        
        self._require_token(TokenType.LPAREN, f"Expected '(' after type keyword '{type_name}'.")
        args = self._try_parse_arguments()
        self._require_token(TokenType.RPAREN, f"Expected ')' after arguments for '{type_name}'.")
        
        return TypeInstantiationExpression(start_pos, type_name, args)

    def _try_parse_arguments(self) -> List[Expression]:
        """arguments = expression, { ",", expression } ;"""
        first_arg = self._try_parse_expression()
        if not first_arg:
            return []

        args = [first_arg]
        args.extend(self._parse_comma_separated(
            self._try_parse_expression,
            "Expected expression after ','."
        ))

        return args
    
    def _try_parse_literal(self) -> Expression | None:
        """literal = int_literal | float_literal | bool_literal | string_literal ;"""
        NodeClass = LITERAL_NODES.get(self._current_token.type)
        if NodeClass:
            start_pos = self._get_pos()
            val = self._current_token.value
            self.next_token()
            return NodeClass(start_pos, val)
            
        return None
