import re
from typing import TypedDict
from error import *

number_pattern = r"^(0x[0-9A-Fa-f]+|\d+)$";
escape_chars: dict[str, str] = {
    'n': '\n',
    't': '\t',
    "'": "'",
    '"': '"',
    '\\': '\\',
    ',': ',',
    '.': '.',
    '+': '+',
    '-': '-',
}

keywords: list[str] = ["if", "else", "while", "goto", "return", "break", "continue"]

class token(TypedDict):
    kind: str
    value: str
    line: int
    column: int

c_types: list[str] = ["int", "char", "float"]

def make_token(value: str, kind: str, line: int, column: int) -> token:
    return {"kind": kind, "value": value, "line": line, "column": column};

def peek(chars: list[str], depth: int) -> str:
    return chars[depth]

def is_alpha(source: str) -> bool:
    return "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ1234567890_".find(source) != -1;

def tokenize(source: str, file: str) -> list[token]:
    tokens: list[token] = [];
    chars: list[str] = list(source);
    line: int = 1;
    column: int = 1;

    while len(chars) > 0:
        char = chars[0]

        if char in ("\n", "\r"):
            chars.pop(0)
            line += 1
            column = 1
            continue

        if char in (" ", "\t"):
            chars.pop(0)
            column += 1
            continue

        match char:
            case "{":
                chars.pop(0)
                tokens.append(make_token("{", "{", line, column))
                column += 1
            
            case "}":
                chars.pop(0)
                tokens.append(make_token("}", "}", line, column))
                column += 1

            case "[":
                chars.pop(0)
                tokens.append(make_token("[", "[", line, column))
                column += 1

            case "]":
                chars.pop(0)
                tokens.append(make_token("]", "]", line, column))
                column += 1

            case "(":
                chars.pop(0)
                tokens.append(make_token("(", "(", line, column))
                column += 1

            case ")":
                chars.pop(0)
                tokens.append(make_token(")", ")", line, column))
                column += 1

            case "+" | "-" | "*" | "/":
                chars.pop(0)
                if chars[0] == "=":
                    chars.pop(0);
                    tokens.append(make_token(char + "=", char + "=", line, column))
                    column += 2
                    continue;
                tokens.append(make_token(char, char, line, column))
                column += 1

            case  "&" | ";" | ":" | "." | ",":
                chars.pop(0)
                tokens.append(make_token(char, char, line, column))
                column += 1

            case ">":
                chars.pop(0)
                if len(chars) > 0 and chars[0] == "=":
                    chars.pop(0)
                    tokens.append(make_token(">=", ">=", line, column))
                    column += 2
                else:
                    tokens.append(make_token(">", ">", line, column))
                    column += 1

            case "<":
                chars.pop(0)
                if len(chars) > 0 and chars[0] == "=":
                    chars.pop(0)
                    tokens.append(make_token("<=", "<=", line, column))
                    column += 2
                else:
                    tokens.append(make_token("<", "<", line, column))
                    column += 1

            case "=":
                chars.pop(0)
                if len(chars) > 0 and chars[0] == "=":
                    chars.pop(0)
                    tokens.append(make_token("==", "==", line, column))
                    column += 2
                else:
                    tokens.append(make_token("=", "=", line, column))
                    column += 1

            case "!":
                chars.pop(0)
                if len(chars) > 0 and chars[0] == "=":
                    chars.pop(0)
                    tokens.append(make_token("!=", "!=", line, column))
                    column += 2
                else:
                    tokens.append(make_token("!", "!", line, column))
                    column += 1

            case "'":
                start_col = column
                chars.pop(0)  # '
                column += 1
                
                if chars[0] == "\\":
                    chars.pop(0)
                    escaped = chars.pop(0)
                    chars.pop(0)  # '
                    column += 3
                    value = escape_chars.get(escaped, "")
                    tokens.append(make_token(value, "char", line, start_col))
                else:
                    value = chars.pop(0)
                    chars.pop(0)  # '
                    column += 2
                    tokens.append(make_token(value, "char", line, start_col))

            case '"':  # string literal
                start_col = column
                chars.pop(0)    #  "
                column += 1
                s = ""
                while len(chars) > 0 and chars[0] != '"':
                    s += chars.pop(0)
                    column += 1
                chars.pop(0)    #  "
                column += 1
                tokens.append(make_token(s, "string", line, start_col))

            case _:
                if char.isdigit():
                    start_col = column
                    number = ""
                    while len(chars) > 0 and chars[0].isalnum():
                        number += chars.pop(0)
                        column += 1
                    if not re.match(number_pattern, number):
                        error("lexer", "Invalid number syntax!", file, line, start_col)
                    tokens.append(make_token(number, "number", line, start_col))
                    continue

                if is_alpha(char):
                    start_col = column
                    ident = ""
                    while len(chars) > 0 and is_alpha(chars[0]):
                        ident += chars.pop(0)
                        column += 1
                    if ident in c_types:
                        tokens.append(make_token(ident, "type", line, start_col))
                    elif ident in keywords:
                        tokens.append(make_token(ident, "keyword", line, start_col))
                    else:
                        tokens.append(make_token(ident, "identifier", line, start_col))
                    continue

                chars.pop(0)
                column += 1
            
    return tokens;