from lexer.lexer import Lexer
from lexer.tokens import Token, TokenType, VALID_TYPE_TOKENS
from parser.error_handler import ErrorHandler
from parser.syntax_tree import *


class Parser:
    def __init__(self, lexer: Lexer, error_handler: ErrorHandler) -> None:
        self._lexer = lexer
        self._error_handler = error_handler
        self._current_token: Token = None
        self.next_token()

    def next_token(self):
        self._current_token = self.lexer.get_next_token()
        while self._current_token.type == TokenType.COMMENT:
            self._current_token = self.lexer.get_next_token()

    def parse_program(self) -> Program:
        """program = { global_declaration } ;"""

        functions: Dict[str, FunctionDeclaration] = {}
        enums: Dict[str, EnumDeclaration] = {}

        declaration = self._try_parse_global_declaration()

        while declaration:
            decl_name = declaration.name

            existing_func = functions.get(decl_name)
            existing_enum = enums.get(decl_name)

            if existing_func or existing_enum:
                self._report_error(f"Redefinition of identifier '{decl_name}'.", fatal=False)
            else:
                match declaration:
                    case FunctionDeclaration():
                        functions[decl_name] = declaration
                    case EnumDeclaration():
                        enums[decl_name] = declaration

            declaration = self._try_parse_global_declaration()

        if self._current_token.type != TokenType.EOF:
            self._report_error(
                f"Global declaration (function or enum) expected, but got '{self._current_token.value}'.",
                fatal=True
            )
        
        return Program(functions=functions, enums=enums)
    
    def _get_pos(self) -> Position:
        return Position(
            line=self._current_token.line,
            column=self._current_token.column
        )

    def _report_error(self, error_msg: str, fatal: bool = True) -> None:
        self._error_handler.report_syntax_error(self._current_token, error_msg)
        
        if fatal or self._error_handler.should_abort():
            raise Exception("Compilation aborted due to syntax errors.")

    def _must_be(self, expected_type: TokenType, error_msg: str, fatal: bool = True):
        if self._current_token.type != expected_type:
            self._report_error(error_msg, fatal)
            return None
            
        value = self._current_token.value
        self.next_token()
        
        return value

    def _parse_comma_separated(self, parse_function, error_msg: str) -> list:
        """{ ",", item }"""
        items = []
        while self._current_token.type == TokenType.COMMA:
            self.next_token() # ','

            item = parse_function()
            if not item:
                self._report_error(error_msg, fatal=True)
                
            items.append(item)
            
        return items

    def _try_parse_global_declaration(self) -> FunctionDeclaration | EnumDeclaration | None:
        """global_declaration = function_def | enum_def ;"""
        return self._try_parse_enum_def() or self._try_parse_function_def()

    def _try_parse_enum_def(self) -> EnumDeclaration | None:
        """enum_def = "enum", identifier, "{", enum_item, { ",", enum_item }, "}" ;"""
        
        # enum
        if self._current_token.type != TokenType.ENUM:
            return None

        start_pos = self._get_pos()
        self.next_token()

        # identifier
        name = self._must_be(TokenType.IDENTIFIER, "Expected enum name after 'enum' keyword.")

        # '{'
        self._must_be(TokenType.LBRACE, f"Expected '{{' after enum name '{name}'.")

        # enum_item
        first_item = self._try_parse_enum_item()
        if not first_item:
            self._report_error("Enum must contain at least one item.")
        
        # { ",", enum_item }
        items = [first_item] if first_item else []

        items.extend(self._parse_comma_separated(
            self._try_parse_enum_item, 
            "Expected enum item after ','."
        ))

        # '}'
        self._must_be(TokenType.RBRACE, "Expected '}' at the end of enum definition.")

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

        if self._current_token.type == TokenType.ASSIGN:
            self.next_token() # '='

            # [ "-" ]
            is_negative = False
            if self._current_token.type == TokenType.MINUS:
                is_negative = True
                self.next_token()

            # int_literal
            int_value = self._must_be(TokenType.INT_LITERAL, "Enum item value must be an integer literal.")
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
        name = self._must_be(TokenType.IDENTIFIER, "Expected function name.")
        # '('
        self._must_be(TokenType.LPAREN, f"Expected '(' after function name '{name}'.")
        # [ parameters ]
        parameters = self._try_parse_parameters()
        # ')'
        self._must_be(TokenType.RPAREN, "Expected ')' after parameters.")
        # [ type ]
        return_type = self._try_parse_type()
        # block
        body = self._try_parse_block()
        if not body:
            self._report_error(f"Expected '{{' to start body of function '{name}'.")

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
        
        param_name = self._must_be(TokenType.IDENTIFIER, "Expected parameter name.")

        default_val = None
        # [ "=", expression ]
        if self._current_token.type == TokenType.ASSIGN:
            self.next_token() # '='
            default_val = self._try_parse_expression()
            if not default_val:
                self._report_error("Expected expression after '=' for default parameter value.")

        return Parameter(
            position=start_pos,
            type_name=param_type,
            name=param_name,
            default_value=default_val
        )

    def _try_parse_type(self) -> str | None:
        """type = type_keyword | identifier ;"""
        if self._current_token.type in VALID_TYPE_TOKENS:
            type_name = self._current_token.value
            self.next_token()
            return type_name
        
        return None

    

    def _try_parse_expression(self):
        pass


    # def _try_parse_statement(self) -> Statement | None:
    #     statement_readers = (
    #         self._try_parse_block,
    #         self._try_parse_while_statement
    #         # TODO: add more readers
    #     )

    #     for try_read_statement in statement_readers:
    #         statement = try_read_statement()
    #         if statement:
    #             return statement
        
    #     return None

    # def _try_parse_block(self):
    #     if self._current_token.type != TokenType.LBRACE:
    #         return None
        
    #     self.next_token()

    #     statements = []
    #     statement = self._try_parse_statement()

    #     while statement is not None:
    #         statements.append(statement)
    #         statement = self._try_parse_statement()

    #     if self._current_token.type != TokenType.RBRACE:
    #         self._error_handler.report_syntax_error(
    #             self._current_token,
    #             "Expected '}' at the end of the block."
    #         )
    #     else:
    #         self.next_token()

    #     return Block(statements=statements)

    # def _try_parse_while_statement(self):
    #     if self._current_token.type != TokenType.WHILE:
    #         return None
        
    #     self.next_token()

    #     if self._current_token.type != TokenType.LPAREN:
    #         self._error_handler.report_syntax_error(
    #             self._current_token, 
    #             "Expected '(' after 'while'."
    #         )
    #     else:
    #         self.next_token()

    #     expression = self._try_parse_expression()

    #     if expression is None:
    #         self._error_handler.report_syntax_error(
    #             self._current_token,
    #             "Expected expression costam dopisac trzeba jeszcze"
    #         )
    #         # moze dodac pozniej jakis lepszy rozdzaj wyjatku czy cos, ale na razie nie ma co sie tym przejmowac
    #         raise Exception("Missing expression in while statement.")
        
    #     if self._current_token.type != TokenType.RPAREN:
    #         self._error_handler.report_syntax_error(
    #             self.current_token,
    #             "Expected ')' after condition"
    #         )
    #     else:
    #         self.next_token()

    #     block = self._try_parse_block()

    #     if block is None:
    #         self._error_handler.report_syntax_error(
    #             self.current_token,
    #             "Tutaj tez trzeba dac jakis komunikat i guess"
    #         )
    #         raise Exception("Missing block in while statement.")

    #     return WhileStatement(tutaj dac jakies lepsze argumenty)




# prowadzacy mowil cos tez ze ten kawalek kodu mozna opakowac w funkcje pomocnicza:
        # if (token.type != TokenTypes.LEFT_CURLY)
        #   return null;
        # next_token();
