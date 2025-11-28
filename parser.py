from lexer import *

class parser:
    def __init__(self, file: str, source: str):
        self.file = file;
        self.tokens = tokenize(source, file);
        self.nodes = [];
        self.source = source;
        self.end_line = len(self.source.splitlines());
        self.end_column = len(self.source.splitlines()[self.end_line - 1]);

    def parse(self):
        while len(self.tokens) > 0:
            self.nodes.append(self.parse_stmt());
        return self.nodes;
    
    def next(self):
        return self.tokens[1];

    def eat(self):
        return self.tokens.pop(0);
    
    def at(self):
        return self.tokens[0];

    def expect(self, kind: str):
        if len(self.tokens) == 0:
            error("parser", f"Expected '{kind}' at EOF!", self.file, self.end_line, self.end_column + 1);
            return {"kind": "identifier", "value": "eof", "line": 1, "column": 1};
        current_kind = self.eat();
        if current_kind["kind"] == kind:
            return current_kind;
        else:
            error("parser", f"Expected '{kind}', got '{current_kind["kind"]}'!", self.file, current_kind["line"], current_kind["column"]);
            return current_kind;

    def parse_stmt(self):
        current = self.at()
        return_value = None;
        match current["kind"]:
            case "type":
                return_value = self.parse_declaration();
            case _:
                return_value = self.parse_assignment();
        if "expression" in return_value["kind"] or "literal" in return_value["kind"]:
            self.expect(";");

        return return_value;

    def parse_type(self):
        type_decl = self.expect("type");
        type_def = {
            "kind": "default",
            "type": type_decl["value"]
        };

        if self.at()["kind"] == "*":
            pointers = 0;
            while len(self.tokens) > 0 and self.at()["kind"] == "*":
                pointers += 1;
                self.eat();
            type_def = {
                "kind": "pointer",
                "type": type_decl["value"],
                "pointers": pointers
            };
        if self.at()["kind"] == "[":
            arrays = [];
            while len(self.tokens) > 0 and self.at()["kind"] == "[":
                self.eat();
                arrays.append(self.at()["kind"] != "]" and self.eat()["value"] or "0")
                self.expect("]")
            type_def = {
                "kind": "array",
                "type": type_def,
                "depth": arrays,
            };
        return type_def;

    def parse_assignment(self):
        left = self.parse_array();
        current_operator = self.at()["kind"];

        if current_operator == "=" or current_operator == "+=" or current_operator == "-=" or current_operator == "*=" or current_operator == "/=":
            self.eat();

            right = self.parse_array();
            left = {
                "kind": "assignment_expression",
                "operator": current_operator,
                "left": left,
                "right": right
            };

        return left;

    def parse_declaration(self):
        declarations = {"kind": "declarations", "declarations": []};
        type_decl = self.parse_type();
        while True:
            identifier = self.expect("identifier");
            declared = None;
            if self.at()["kind"] == "(":
                declared = self.parse_function(type_decl, identifier["value"]);
            else:
                declared = self.parse_variable(type_decl, identifier["value"]);
            declarations["declarations"].append(declared);
            if len(self.tokens) > 0 and self.at()["kind"] == ",":
                self.eat();
                continue
            else:
                break
        return declarations;

    def parse_variable(self, type_decl, identifier: str):
        if self.at()["kind"] == "[":
            arrays = [];
            while len(self.tokens) > 0 and self.at()["kind"] == "[":
                self.eat();
                arrays.append(self.at()["kind"] != "]" and self.eat()["value"] or "0")
                self.expect("]")
            
            value = None;
            if self.at()["kind"] == "=":
                self.eat();
                value = self.parse_array();
        
            if self.at()["kind"] != ",":
                self.expect(";");
            
            return {
                "kind": "variable_declaration",
                "type": {
                    "kind": "array",
                    "type": type_decl,
                    "depth": arrays,
                },
                "name": identifier,
                "value": value
            };
        else:
            value = None;
            if self.at()["kind"] == "=":
                self.eat();
                value = self.parse_array();
                        
            if self.at()["kind"] != ",":
                self.expect(";");
            
            return {
                "kind": "variable_declaration",
                "type": type_decl,
                "name": identifier,
                "value": value
            };

    def parse_block(self):
        block = [];
        if self.at()["kind"] == "{":
            self.eat();
            while len(self.tokens) > 0 and self.at()["kind"] != "}":
                block.append(self.parse_stmt());
            self.expect("}");
        else:
            block.append(self.parse_stmt());
        return block;

    def parse_function(self, type_decl, identifier: str):
        params = [];
        self.eat();
        while len(self.tokens) > 0 and self.at()["kind"] != ")":
            type_decl_param = self.parse_type();
            param = self.at()["kind"] == "identifier" and self.eat() or make_token("_", "identifier", 0, 0);
            if self.at()["kind"] == "[":
                arrays = [];
                while len(self.tokens) > 0 and self.at()["kind"] == "[":
                    self.eat();
                    arrays.append(self.at()["kind"] != "]" and self.eat()["value"] or "0")
                    self.expect("]")
                params.append({"type": {"kind": "array", "type": type_decl_param, "depth": arrays}, "name": param["value"]});
            else:
                params.append({"type": type_decl_param, "name": param["value"]});
            if self.at()["kind"] != ")":
                self.expect(",");
        self.expect(")");
        body = [];
        if self.at()["kind"] != "," and self.at()["kind"] != ";":
            body = self.parse_block();
        elif self.at()["kind"] == ";":
            self.expect(";");
        return {
            "kind": "function_declaration",
            "return": type_decl,
            "name": identifier,
            "params": params,
            "body": body
        };

    def parse_array(self):
        if self.at()["kind"] != "{":
            return self.parse_addition();

        self.eat();
        array = [];

        while len(self.tokens) > 0 and self.at()["kind"] != "}":
             array.append(self.parse_array());
             if self.at()["kind"] != "}":
                 self.expect(",");
        self.expect("}");
        return {
            "kind": "array_literal",
            "value": array
        };

    def parse_division(self):
        left = self.parse_member_call();
        
        while len(self.tokens) > 0 and self.at()["kind"] == "/":
            operator = self.eat()["value"];
            right = self.parse_member_call();

            left = {
                "kind": "binary_expression",
                "operator": operator,
                "left": left,
                "right": right
            };

        return left;

    def parse_multiplication(self):
        left = self.parse_division();
        
        while len(self.tokens) > 0 and self.at()["kind"] == "*":
            operator = self.eat()["value"];
            right = self.parse_division();

            left = {
                "kind": "binary_expression",
                "operator": operator,
                "left": left,
                "right": right
            };

        return left;

    def parse_subtraction(self):
        left = self.parse_multiplication();
        
        while len(self.tokens) > 0 and self.at()["kind"] == "-":
            operator = self.eat()["value"];
            right = self.parse_multiplication();

            left = {
                "kind": "binary_expression",
                "operator": operator,
                "left": left,
                "right": right
            };

        return left;

    def parse_addition(self):
        left = self.parse_subtraction();
        
        while len(self.tokens) > 0 and self.at()["kind"] == "+":
            operator = self.eat()["value"];
            right = self.parse_subtraction();

            left = {
                "kind": "binary_expression",
                "operator": operator,
                "left": left,
                "right": right
            };

        return left;

    def parse_args(self):
        self.expect("(");
        args = [self.parse_addition()];
        while len(self.tokens) > 0 and self.at()["kind"] == ",":
            self.eat();
            args.append(self.parse_addition());
        self.expect(")");
        return args;

    def parse_call(self, caller):
        call_expression = {
            "kind": "call_expression",
            "caller": caller,
            "args": self.parse_args()
        };

        if self.at()["kind"] == "(":
            call_expression = self.parse_call(call_expression);

        return call_expression;

    def parse_member_call(self):
        member = self.parse_member();

        if self.at()["kind"] == "(":
            return self.parse_call(member);
    
        return member;

    def parse_member(self):
        array = self.parse_primary();

        while len(self.tokens) > 0 and (self.at()["kind"] == "." or self.at()["kind"] == "["):
            computed: bool = False;
            member = None;

            if self.at()["kind"] == ".":
                self.eat();
                computed = False;
                member = self.parse_primary();
            elif self.at()["kind"] == "[":
                self.eat();
                computed = True;
                member = self.parse_array();
                self.eat();
            
            array = {
                "kind": "member_expression",
                "computed": computed,
                "array": array,
                "member": member
            };
        return array;

    def parse_primary(self):
        current = self.at();
        match current["kind"]:
            case "identifier":
                return {"kind": "identifier_literal", "value": self.eat()["value"]};
            case "number":
                return {"kind": "number_literal", "value": int(self.eat()["value"])};
            case "string":
                return {"kind": "string_literal", "value": self.eat()["value"]};
            case "char":
                return {"kind": "char_literal", "value": self.eat()["value"]};
            case "(":
                self.eat();
                value = self.parse_stmt();
                self.expect(")");
                return value;
            case _:
                return {"kind": "identifier_literal", "value": self.eat()["value"]};


        

            
