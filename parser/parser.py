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

    # tutaj trzeba dac typehint
    def parse_program(self):
        """program = { global_declaration } ;"""

        functions: Dict[str, FunctionDeclaration] = {}
        enums: Dict[str, EnumDeclaration] = {}

        declaration = self._try_parse_global_declaration()

        while declaration:
            decl_name = declaration.name

            existing_func = functions.get(decl_name)
            existing_enum = enums.get(decl_name)

            if existing_func or existing_enum:
                self._error_handler.report_syntax_error(
                    self._current_token,
                    f"Redefinition of identifier '{decl_name}'"
                )
            else:
                match declaration:
                    case FunctionDeclaration():
                        functions[decl_name] = declaration
                    case EnumDeclaration():
                        enums[decl_name] = declaration

            declaration = self._try_parse_global_declaration()

        if self._current_token.type != TokenType.EOF:
            self._error_handler.report_syntax_error(
                self._current_token,
                f"Global declaration (function or enum) expected, but got '{self._current_token.value}'."
            )
            raise Exception("Global declaration expected.")
        
        return Program(functions=functions, enums=enums)
    
    def _try_parse_global_declaration(self) -> FunctionDeclaration | EnumDeclaration | None:
        """global_declaration = identifier, ( function_tail | enum_tail ) ;"""
        if self._current_token.type != TokenType.IDENTIFIER:
            return None
        
        start_pos = self._get_pos()
        name = self._current_token.value
        self.next_token()

        tail_parsers = (
            self._try_parse_enum_tail,
            self._try_parse_function_tail
        )
        for try_parse_tail in tail_parsers:
            declaration = try_parse_tail(name, start_pos)
            if declaration:
                return declaration

        self._error_handler.report_syntax_error(
            self._current_token,
            f"Expected '(' for function or '{{' for enum after '{name}'."
        )
        raise Exception("Invalid global declaration structure.")

    def _try_parse_enum_tail(self, name: str, start_pos: Position) -> EnumDeclaration | None:
        pass

    def _try_parse_function_tail(self, name: str, start_pos: Position) -> FunctionDeclaration | None:
        """function_tail = "(", [ parameters ], ")", [ type ], block ;"""
        if self._current_token.type != TokenType.LPAREN:
            return None
        
        self.next_token() # '('

        parameters = self._try_parse_parameters()

        if self._current_token.type != TokenType.RPAREN:
            self._error_handler.report_syntax_error(self._current_token, "Expected ')' after parameters.")
            raise Exception("Missing ')' in function declaration.")

        self.next_token() # ')'

        return_type = self._try_parse_type()

        body = self._try_parse_block()
        if not body:
            self._error_handler.report_syntax_error(
                self._current_token, 
                f"Expected '{{' to start function '{name}' body."
            )
            raise Exception("Missing block in function declaration.")

        return FunctionDeclaration(
            position=start_pos,
            name=name,
            return_type=return_type,
            parameters=parameters,
            body=body
        )

    def _try_parse_parameters(self) -> List[Parameter]:
        """parameters = parameter, { ",", parameter } ;"""
        parameters = []

        first_param = self._try_parse_single_parameter()
        if not first_param:
            return parameters
        
        parameters.append(first_param)

        while self._current_token.type == TokenType.COMMA:
            self.next_token()

            next_param = self._try_parse_single_parameter()
            if not next_param:
                self._error_handler.report_syntax_error(self._current_token, "Expected parameter after ','.")
                raise Exception("Invalid parameter list structure.")
                
            parameters.append(next_param)

        return parameters

    def _try_parse_single_parameter(self) -> Parameter | None:
        """parameter = type, identifier, [ "=", expression ] ;"""
        start_pos = self._get_pos()

        param_type = self._try_parse_type()
        if not param_type:
            return None
        
        if self._current_token.type != TokenType.IDENTIFIER:
            self._error_handler.report_syntax_error(self._current_token, "Expected parameter name.")
            raise Exception("Invalid parameter name.")
        
        param_name = self._current_token.value
        self.next_token()

        default_val = None
        if self._current_token.type == TokenType.ASSIGN:
            self.next_token()
            
            default_val = self._try_parse_expression()
            
            if default_val is None:
                self._error_handler.report_syntax_error(self._current_token, "Expected expression after '='.")
                raise Exception("Missing default value expression.")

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
