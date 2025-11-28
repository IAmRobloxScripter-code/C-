error_types: dict[str, str] = {
    "lexer": "Lexer Error[{}:{}:{}]: {}",
    "parser": "Parser Error[{}:{}:{}]: {}",
    "compiler": "Compiler Error[{}:{}:{}]: {}"
};

def error(error_type: str, error_message: str, file: str, line: int, column: int):
    print(error_types[error_type].format(file, line, column, error_message));
    exit(1);