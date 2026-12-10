#!/usr/bin/env python3
"""Deterministic two-pass MOS 6502 assembler used by the native engine builder.

The project previously embedded every injected routine as hand-written hex.
That is unmaintainable for an extensible campaign dispatcher, so engine source
is written in ordinary 6502 assembly and assembled here with no third-party
dependency. Only documented opcodes are emitted; branches are range checked and
forward references are resolved by repeating the shrink pass until stable.

Supported syntax
----------------
    label:          global label (scoped to the assembled image)
    .local          local label, scoped to the most recent global label
    name = expr     constant, may refer to later labels
    .org expr       set the program counter (must not move backwards)
    .byte e[, e..]  raw bytes, expressions may be 0..255
    .word e[, e..]  little-endian 16-bit words
    .res n[, fill]  reserve n bytes (default 0)
    .text "ascii"   ASCII bytes, no escapes
    ; comment       to end of line

Expressions support labels, decimal/hex ($)/binary (%), character literals,
parentheses, unary minus, <low/ >high, and + - * / & | ^ << >>.

An absolute operand below $100 is automatically shortened to zero page when the
mnemonic has a zero-page form. Write ``a:expr`` to force absolute addressing or
``z:expr`` to force zero page (the latter fails if the value is not < $100).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

# mode -> instruction length
MODE_SIZE = {
    "imp": 1, "acc": 1, "imm": 2, "zp": 2, "zpx": 2, "zpy": 2,
    "abs": 3, "absx": 3, "absy": 3, "ind": 3, "indx": 2, "indy": 2, "rel": 2,
}

OPCODES = {
    "adc": {"imm": 0x69, "zp": 0x65, "zpx": 0x75, "abs": 0x6D, "absx": 0x7D, "absy": 0x79, "indx": 0x61, "indy": 0x71},
    "and": {"imm": 0x29, "zp": 0x25, "zpx": 0x35, "abs": 0x2D, "absx": 0x3D, "absy": 0x39, "indx": 0x21, "indy": 0x31},
    "asl": {"acc": 0x0A, "zp": 0x06, "zpx": 0x16, "abs": 0x0E, "absx": 0x1E},
    "bcc": {"rel": 0x90}, "bcs": {"rel": 0xB0}, "beq": {"rel": 0xF0},
    "bit": {"zp": 0x24, "abs": 0x2C},
    "bmi": {"rel": 0x30}, "bne": {"rel": 0xD0}, "bpl": {"rel": 0x10},
    "brk": {"imp": 0x00}, "bvc": {"rel": 0x50}, "bvs": {"rel": 0x70},
    "clc": {"imp": 0x18}, "cld": {"imp": 0xD8}, "cli": {"imp": 0x58}, "clv": {"imp": 0xB8},
    "cmp": {"imm": 0xC9, "zp": 0xC5, "zpx": 0xD5, "abs": 0xCD, "absx": 0xDD, "absy": 0xD9, "indx": 0xC1, "indy": 0xD1},
    "cpx": {"imm": 0xE0, "zp": 0xE4, "abs": 0xEC},
    "cpy": {"imm": 0xC0, "zp": 0xC4, "abs": 0xCC},
    "dec": {"zp": 0xC6, "zpx": 0xD6, "abs": 0xCE, "absx": 0xDE},
    "dex": {"imp": 0xCA}, "dey": {"imp": 0x88},
    "eor": {"imm": 0x49, "zp": 0x45, "zpx": 0x55, "abs": 0x4D, "absx": 0x5D, "absy": 0x59, "indx": 0x41, "indy": 0x51},
    "inc": {"zp": 0xE6, "zpx": 0xF6, "abs": 0xEE, "absx": 0xFE},
    "inx": {"imp": 0xE8}, "iny": {"imp": 0xC8},
    "jmp": {"abs": 0x4C, "ind": 0x6C},
    "jsr": {"abs": 0x20},
    "lda": {"imm": 0xA9, "zp": 0xA5, "zpx": 0xB5, "abs": 0xAD, "absx": 0xBD, "absy": 0xB9, "indx": 0xA1, "indy": 0xB1},
    "ldx": {"imm": 0xA2, "zp": 0xA6, "zpy": 0xB6, "abs": 0xAE, "absy": 0xBE},
    "ldy": {"imm": 0xA0, "zp": 0xA4, "zpx": 0xB4, "abs": 0xAC, "absx": 0xBC},
    "lsr": {"acc": 0x4A, "zp": 0x46, "zpx": 0x56, "abs": 0x4E, "absx": 0x5E},
    "nop": {"imp": 0xEA},
    "ora": {"imm": 0x09, "zp": 0x05, "zpx": 0x15, "abs": 0x0D, "absx": 0x1D, "absy": 0x19, "indx": 0x01, "indy": 0x11},
    "pha": {"imp": 0x48}, "php": {"imp": 0x08}, "pla": {"imp": 0x68}, "plp": {"imp": 0x28},
    "rol": {"acc": 0x2A, "zp": 0x26, "zpx": 0x36, "abs": 0x2E, "absx": 0x3E},
    "ror": {"acc": 0x6A, "zp": 0x66, "zpx": 0x76, "abs": 0x6E, "absx": 0x7E},
    "rti": {"imp": 0x40}, "rts": {"imp": 0x60},
    "sbc": {"imm": 0xE9, "zp": 0xE5, "zpx": 0xF5, "abs": 0xED, "absx": 0xFD, "absy": 0xF9, "indx": 0xE1, "indy": 0xF1},
    "sec": {"imp": 0x38}, "sed": {"imp": 0xF8}, "sei": {"imp": 0x78},
    "sta": {"zp": 0x85, "zpx": 0x95, "abs": 0x8D, "absx": 0x9D, "absy": 0x99, "indx": 0x81, "indy": 0x91},
    "stx": {"zp": 0x86, "zpy": 0x96, "abs": 0x8E},
    "sty": {"zp": 0x84, "zpx": 0x94, "abs": 0x8C},
    "tax": {"imp": 0xAA}, "tay": {"imp": 0xA8}, "tsx": {"imp": 0xBA},
    "txa": {"imp": 0x8A}, "txs": {"imp": 0x9A}, "tya": {"imp": 0x98},
}

# Reverse table for the disassembler: opcode -> (mnemonic, mode)
DECODE = {
    opcode: (mnemonic, mode)
    for mnemonic, modes in OPCODES.items()
    for mode, opcode in modes.items()
}
DECODE[0x00] = ("brk", "imp")


class AssemblyError(ValueError):
    """Raised for invalid syntax, ranges or unresolved symbols."""


class _Unknown:
    __slots__ = ()

    def __repr__(self):
        return "<unresolved>"


UNKNOWN = _Unknown()


@dataclass
class Line:
    number: int
    source: str
    label: str | None = None
    local: str | None = None
    mnemonic: str | None = None
    operand: str | None = None
    directive: str | None = None
    args: str | None = None


@dataclass
class Assembly:
    origin: int
    data: bytes
    symbols: dict[str, int]
    listing: list[str] = field(default_factory=list)

    def hexdump(self) -> str:
        return " ".join(f"{byte:02X}" for byte in self.data)


_TOKENS = "+-*/&|^<>()"


def _tokenize(text):
    tokens = []
    index = 0
    while index < len(text):
        char = text[index]
        if char.isspace():
            index += 1
        elif char in "$%'":
            if char == "'":
                end = index + 2 if text[index + 1:index + 2] != "'" else index + 3
                literal = text[index:end]
                tokens.append(("num", ord(literal[1])))
                index = end
                continue
            digits = ""
            index += 1
            while index < len(text) and (text[index].isalnum()):
                digits += text[index]
                index += 1
            if not digits:
                raise AssemblyError(f"Malformed number near {text!r}")
            base = 16 if char == "$" else 2
            try:
                tokens.append(("num", int(digits, base)))
            except ValueError as error:
                raise AssemblyError(f"Malformed number ${digits}") from error
        elif char.isdigit():
            digits = ""
            while index < len(text) and text[index].isalnum():
                digits += text[index]
                index += 1
            try:
                tokens.append(("num", int(digits)))
            except ValueError as error:
                raise AssemblyError(f"Malformed number {digits}") from error
        elif char.isalpha() or char in "._":
            name = ""
            while index < len(text) and (text[index].isalnum() or text[index] in "._"):
                name += text[index]
                index += 1
            tokens.append(("id", name))
        elif text[index:index + 2] in ("<<", ">>"):
            tokens.append(("op", text[index:index + 2]))
            index += 2
        elif char in _TOKENS:
            tokens.append(("op", char))
            index += 1
        else:
            raise AssemblyError(f"Unexpected character {char!r} in {text!r}")
    return tokens


class _Expr:
    """Recursive-descent expression evaluator over the token list."""

    PRECEDENCE = {
        "|": 1, "^": 2, "&": 3, "<<": 4, ">>": 4,
        "+": 5, "-": 5, "*": 6, "/": 6,
    }

    def __init__(self, tokens, resolver, position=0):
        self.tokens = tokens
        self.index = position
        self.resolver = resolver

    def parse(self):
        value = self._binary(0)
        if self.index != len(self.tokens):
            raise AssemblyError("Trailing tokens in expression")
        return value

    def peek(self):
        return self.tokens[self.index] if self.index < len(self.tokens) else (None, None)

    def _binary(self, minimum):
        left = self._unary()
        while True:
            kind, token = self.peek()
            if kind != "op" or token not in self.PRECEDENCE or self.PRECEDENCE[token] < minimum:
                return left
            self.index += 1
            right = self._binary(self.PRECEDENCE[token] + 1)
            left = self._apply(token, left, right)

    def _apply(self, operator, left, right):
        if left is UNKNOWN or right is UNKNOWN:
            return UNKNOWN
        if operator == "+":
            return left + right
        if operator == "-":
            return left - right
        if operator == "*":
            return left * right
        if operator == "/":
            if right == 0:
                raise AssemblyError("Division by zero in expression")
            return left // right
        if operator == "&":
            return left & right
        if operator == "|":
            return left | right
        if operator == "^":
            return left ^ right
        if operator == "<<":
            return left << right
        if operator == ">>":
            return left >> right
        raise AssemblyError(f"Unsupported operator {operator}")

    def _unary(self):
        kind, token = self.peek()
        if kind == "op" and token in ("<", ">", "-", "+", "("):
            self.index += 1
            if token == "(":
                value = self._binary(0)
                if self.peek() != ("op", ")"):
                    raise AssemblyError("Missing closing parenthesis")
                self.index += 1
                return value
            if token == "<":
                value = self._unary()
                return UNKNOWN if value is UNKNOWN else value & 0xFF
            if token == ">":
                value = self._unary()
                return UNKNOWN if value is UNKNOWN else (value >> 8) & 0xFF
            if token == "-":
                value = self._unary()
                return UNKNOWN if value is UNKNOWN else -value
            if token == "+":
                return self._unary()
            raise AssemblyError(f"Unexpected operator {token}")
        if kind == "num":
            self.index += 1
            return token
        if kind == "id":
            self.index += 1
            return self.resolver(token)
        raise AssemblyError("Expected an expression")


def evaluate(text, resolver):
    return _Expr(_tokenize(text), resolver).parse()


@dataclass
class _Statement:
    line: Line
    mode: str
    expr: str | None
    size: int


class Assembler:
    def __init__(self, origin=0x8000):
        if not 0 <= origin <= 0xFFFF:
            raise AssemblyError("Invalid origin")
        self.origin = origin

    # -- parsing ---------------------------------------------------------
    def _parse(self, source):
        statements = []
        constants = {}
        for number, raw in enumerate(source.splitlines(), start=1):
            text = raw.split(";", 1)[0].rstrip()
            if not text.strip():
                statements.append(_Statement(Line(number, raw), "blank", None, 0))
                continue
            body = text.strip()
            local = None
            label = None
            if body.startswith("."):
                first = body.split(None, 1)[0]
                if first.lower() in (".org", ".byte", ".word", ".res", ".text"):
                    parts = body.split(None, 1)
                    directive = parts[0].lower()
                    argument = parts[1].strip() if len(parts) > 1 else ""
                    statements.append(
                        _Statement(Line(number, raw), directive[1:], argument,
                                   0 if directive == ".org" else 0))
                    continue
                if first.endswith(":") and first[1:-1].isidentifier():
                    local = first[1:-1]
                    body = body[len(first):].strip()
                elif first[1:].isidentifier():
                    local = first[1:]
                    body = body[len(first):].strip()
                else:
                    raise AssemblyError(f"line {number}: unknown directive {first}")
            else:
                match = re.match(r"^([A-Za-z_][A-Za-z0-9_]*):", body)
                if match:
                    label = match.group(1)
                    body = body[match.end():].strip()
            if not body:
                statements.append(_Statement(Line(number, raw, label, local), "label", None, 0))
                continue
            if label is not None or local is not None:
                statements.append(_Statement(Line(number, raw, label, local), "label", None, 0))
                label = local = None
            if body.startswith("."):
                first = body.split(None, 1)[0]
                if first.lower() in (".org", ".byte", ".word", ".res", ".text"):
                    parts = body.split(None, 1)
                    directive = parts[0].lower()
                    argument = parts[1].strip() if len(parts) > 1 else ""
                    statements.append(_Statement(Line(number, raw, label, local), directive[1:], argument, 0))
                    continue
                raise AssemblyError(f"line {number}: unexpected directive after label")
            if body[0] == "=" or ("=" in body and body.split("=", 1)[0].strip().isidentifier()
                                  and body.split("=", 1)[0].strip().lower() not in OPCODES):
                name, _, value = body.partition("=")
                name = name.strip()
                if not name.isidentifier():
                    raise AssemblyError(f"line {number}: invalid constant name")
                constants[name] = value.strip()
                statements.append(_Statement(Line(number, raw, label, local), "const", value.strip(), 0))
                continue
            parts = body.split(None, 1)
            mnemonic = parts[0].lower()
            operand = parts[1].strip() if len(parts) > 1 else None
            if mnemonic not in OPCODES:
                raise AssemblyError(f"line {number}: unknown mnemonic {mnemonic!r}")
            statements.append(_Statement(Line(number, raw, label, local, mnemonic), "op", operand, 0))
        return statements, constants

    # -- sizing ----------------------------------------------------------
    def _resolve(self, name, symbols, constants, scope):
        if name.startswith(".") and scope:
            qualified = f"{scope}{name}"
            value = symbols.get(qualified)
            return UNKNOWN if value is None or value is UNKNOWN else value
        if name in symbols:
            return symbols[name] if symbols[name] is not UNKNOWN else UNKNOWN
        if name in constants:
            return evaluate(constants[name], lambda other: self._resolve(other, symbols, constants, None))
        if scope and f"{scope}.{name}" in symbols:
            value = symbols[f"{scope}.{name}"]
            return UNKNOWN if value is UNKNOWN else value
        return UNKNOWN

    def _operand_mode(self, operand, mnemonic, symbols, constants, scope):
        text = operand.strip()
        if text.lower() == "a":
            return "acc", None
        if text.lower() == "acc":
            return "acc", None
        if text.startswith("#"):
            return "imm", text[1:]
        if text.startswith("(") and text.lower().endswith(",x)"):
            return "indx", text[1:-3]
        if text.startswith("(") and text.lower().endswith("),y"):
            return "indy", text[1:-3]
        if text.startswith("(") and text.endswith(")"):
            return "ind", text[1:-1]
        lower = text.lower()
        if lower.endswith(",x"):
            return ("absx" if not lower.startswith("z:") else "zpx"), text[:-2].removeprefix("z:").removeprefix("a:")
        if lower.endswith(",y"):
            return ("absy" if not lower.startswith("z:") else "zpy"), text[:-2].removeprefix("z:").removeprefix("a:")
        forced_zp = text.startswith("z:")
        forced_abs = text.startswith("a:")
        value_text = text.removeprefix("z:").removeprefix("a:")
        value = evaluate(value_text, lambda name: self._resolve(name, symbols, constants, scope))
        if forced_abs:
            return "abs", value_text
        if forced_zp:
            if value is UNKNOWN or value >= 0x100:
                raise AssemblyError(f"{mnemonic} {text}: z: operand is outside zero page")
            return "zp", value_text
        if value is not UNKNOWN and 0 <= value < 0x100 and "zp" in OPCODES[mnemonic]:
            return "zp", value_text
        return "abs", value_text

    def _encode_statement(self, statement, symbols, constants, scope):
        line = statement.line
        if statement.mode == "op":
            mnemonic = statement.line.mnemonic
            operand = statement.expr
            if operand is None:
                mode = "acc" if "acc" in OPCODES[mnemonic] else "imp"
                if mode not in OPCODES[mnemonic]:
                    raise AssemblyError(f"line {line.number}: {mnemonic} requires an operand")
                return OPCODES[mnemonic][mode], mode, None, 1
            mode, expression = self._operand_mode(operand, mnemonic, symbols, constants, scope)
            if mode == "abs" and "abs" not in OPCODES[mnemonic] and "rel" in OPCODES[mnemonic]:
                mode = "rel"
            if mode not in OPCODES[mnemonic]:
                # try zero page forms with indexed modes
                raise AssemblyError(
                    f"line {line.number}: {mnemonic} does not support addressing mode {mode}"
                )
            return OPCODES[mnemonic][mode], mode, expression, MODE_SIZE[mode]
        if statement.mode == "byte":
            values = [evaluate(part, lambda name: self._resolve(name, symbols, constants, scope))
                      for part in statement.expr.split(",")]
            if any(value is UNKNOWN or not 0 <= value <= 255 for value in values):
                raise AssemblyError(f"line {line.number}: .byte needs resolved 0..255 values")
            return None, "data", values, len(values)
        if statement.mode == "word":
            values = [evaluate(part, lambda name: self._resolve(name, symbols, constants, scope))
                      for part in statement.expr.split(",")]
            if any(value is UNKNOWN for value in values):
                raise AssemblyError(f"line {line.number}: unresolved .word value")
            return None, "words", values, 2 * len(values)
        if statement.mode == "res":
            parts = statement.expr.split(",")
            count = evaluate(parts[0], lambda name: self._resolve(name, symbols, constants, scope))
            fill = evaluate(parts[1], lambda name: self._resolve(name, symbols, constants, scope)) if len(parts) > 1 else 0
            if count is UNKNOWN or not 0 <= count <= 0x10000 or fill is UNKNOWN or not 0 <= fill <= 255:
                raise AssemblyError(f"line {line.number}: invalid .res")
            return None, "fill", (bytes((fill,)) * count), count
        if statement.mode == "text":
            if not (statement.expr.startswith('"') and statement.expr.endswith('"')):
                raise AssemblyError(f"line {line.number}: .text needs a quoted string")
            body = statement.expr[1:-1].encode("ascii")
            return None, "fill", body, len(body)
        raise AssemblyError(f"line {line.number}: internal statement error")

    def assemble(self, source: str) -> Assembly:
        statements, constants = self._parse(source)
        if not statements:
            raise AssemblyError("Empty source")
        sizes = [None] * len(statements)
        for _ in range(12):
            symbols: dict[str, int] = {}
            pc = self.origin
            current_global = None
            changed = False
            for index, statement in enumerate(statements):
                line = statement.line
                if statement.mode == "org":
                    value = evaluate(statement.expr, lambda name: self._resolve(name, symbols, constants, None))
                    if value is UNKNOWN:
                        raise AssemblyError(f"line {line.number}: unresolved .org")
                    if value < pc:
                        raise AssemblyError(f"line {line.number}: .org moves backwards")
                    pc = value
                    sizes[index] = 0
                    continue
                if statement.mode == "label":
                    if line.label is not None:
                        current_global = line.label
                        symbols[line.label] = pc
                    if line.local is not None:
                        symbols[f"{current_global}.{line.local}"] = pc
                    sizes[index] = 0
                    continue
                if statement.mode == "blank":
                    sizes[index] = 0
                    continue
                if statement.mode == "const":
                    sizes[index] = 0
                    continue
                if line.local:
                    symbols[f"{current_global}.{line.local}"] = pc
                scope = current_global
                if statement.mode == "op":
                    _, mode, expression, size = self._encode_statement(
                        statement, symbols, constants, scope)
                    # forward zero-page shrink happens on the next pass
                    if sizes[index] is None or sizes[index] != size:
                        changed = True
                    sizes[index] = size
                    pc += size
                else:
                    _, _, _, size = self._encode_statement(statement, symbols, constants, scope)
                    if sizes[index] is None or sizes[index] != size:
                        changed = True
                    sizes[index] = size
                    pc += size
            if not changed:
                break
        else:
            raise AssemblyError("Assembly did not converge")

        # Final emission uses the settled symbol values so forward references
        # resolve even though an earlier label may be defined after its use.
        output = bytearray()
        pc = self.origin
        symbols = dict(symbols)
        current_global = None
        listing = []
        for index, statement in enumerate(statements):
            line = statement.line
            start = pc
            if statement.mode == "org":
                value = evaluate(statement.expr, lambda name: self._resolve(name, symbols, constants, None))
                if value < pc:
                    raise AssemblyError(f"line {line.number}: .org moves backwards")
                output.extend(b"\x00" * (value - pc))
                pc = value
                listing.append(f"{pc:04X}                {line.source}")
                continue
            if statement.mode == "label":
                if line.label is not None:
                    current_global = line.label
                    symbols[line.label] = pc
                if line.local is not None:
                    symbols[f"{current_global}.{line.local}"] = pc
                listing.append(f"{pc:04X}                {line.source}")
                continue
            if line.local:
                symbols[f"{current_global}.{line.local}"] = pc
            if statement.mode == "blank":
                continue
            if statement.mode == "const":
                continue
            opcode, mode, payload, size = self._encode_statement(statement, symbols, constants, current_global)
            if mode in ("data", "words", "fill"):
                if mode == "data":
                    output.extend(payload)
                elif mode == "words":
                    for value in payload:
                        output.extend((value & 0xFF, (value >> 8) & 0xFF))
                else:
                    output.extend(payload)
            else:
                output.append(opcode)
                if mode == "imp" or mode == "acc":
                    pass
                elif mode == "imm":
                    value = evaluate(payload, lambda name: self._resolve(name, symbols, constants, current_global))
                    if value is UNKNOWN or not -128 <= value <= 255:
                        raise AssemblyError(f"line {line.number}: immediate out of range")
                    output.append(value & 0xFF)
                elif mode == "rel":
                    target = evaluate(payload, lambda name: self._resolve(name, symbols, constants, current_global))
                    if target is UNKNOWN:
                        raise AssemblyError(f"line {line.number}: unresolved branch target")
                    displacement = target - (pc + 2)
                    if not -128 <= displacement <= 127:
                        raise AssemblyError(f"line {line.number}: branch out of range")
                    output.append(displacement & 0xFF)
                elif mode in ("zp", "zpx", "zpy", "indx", "indy"):
                    value = evaluate(payload, lambda name: self._resolve(name, symbols, constants, current_global))
                    if value is UNKNOWN or not 0 <= value <= 0xFF:
                        raise AssemblyError(f"line {line.number}: zero-page operand out of range")
                    output.append(value)
                else:  # abs, absx, absy, ind
                    value = evaluate(payload, lambda name: self._resolve(name, symbols, constants, current_global))
                    if value is UNKNOWN or not 0 <= value <= 0xFFFF:
                        raise AssemblyError(f"line {line.number}: absolute operand out of range")
                    output.extend((value & 0xFF, (value >> 8) & 0xFF))
            pc += size
            encoded = " ".join(f"{byte:02X}" for byte in output[start - self.origin:pc - self.origin])
            listing.append(f"{start:04X}  {encoded:<12} {line.source}")
        return Assembly(self.origin, bytes(output), symbols, listing)


def assemble(source: str, origin: int = 0x8000) -> Assembly:
    return Assembler(origin).assemble(source)


def disassemble(data: bytes, origin: int = 0x8000, symbols: dict[str, int] | None = None):
    """Linear-sweep disassembly. Undocumented opcodes are emitted as .byte.

    Returns a list of (address, length, text) tuples. Used to inspect original
    ROM code for RAM claims and to verify injected sites.
    """
    reverse = {value: (key, mode) for key, modes in OPCODES.items() for mode, value in modes.items()}
    result = []
    index = 0
    while index < len(data):
        address = origin + index
        opcode = data[index]
        entry = reverse.get(opcode)
        if entry is None:
            result.append((address, 1, f".byte ${opcode:02X}"))
            index += 1
            continue
        mnemonic, mode = entry
        size = MODE_SIZE[mode]
        if index + size > len(data):
            result.append((address, 1, f".byte ${opcode:02X}"))
            index += 1
            continue
        raw = data[index:index + size]
        if mode == "imp":
            text = mnemonic
        elif mode == "acc":
            text = f"{mnemonic} a"
        elif mode == "imm":
            text = f"{mnemonic} #${raw[1]:02X}"
        elif mode == "rel":
            target = address + 2 + (raw[1] - 256 if raw[1] >= 128 else raw[1])
            text = f"{mnemonic} ${target:04X}"
        elif mode in ("zp", "zpx", "zpy"):
            suffix = {"zp": "", "zpx": ",x", "zpy": ",y"}[mode]
            text = f"{mnemonic} ${raw[1]:02X}{suffix}"
        elif mode in ("indx", "indy"):
            suffix = {"indx": ",x)", "indy": "),y"}[mode]
            text = f"{mnemonic} (${raw[1]:02X}{suffix}"
        else:
            value = raw[1] | (raw[2] << 8)
            suffix = {"abs": "", "absx": ",x", "absy": ",y", "ind": ""}[mode]
            open_paren = "(" if mode == "ind" else ""
            close_paren = ")" if mode == "ind" else ""
            label = ""
            if symbols:
                for name, target in symbols.items():
                    if target == value:
                        label = f"  ; {name}"
                        break
            text = f"{mnemonic} {open_paren}${value:04X}{close_paren}{suffix}{label}"
        result.append((address, size, text))
        index += size
    return result


def self_test():
    source = """
        .org $C000
start:  lda #$10
        sta $07
        sta $0700
        ldx #0
.next   lda table,x
        beq done
        inx
        bne .next
done:   jmp start
table:  .byte 1, 2, 0
        .word start
"""
    result = assemble(source, 0xC000)
    expected = bytes.fromhex(
        "a9 10 85 07 8d 00 07 a2 00 bd 14 c0 f0 03 e8 d0 f8 4c 00 c0 01 02 00 00 c0"
    )
    assert result.data == expected, (result.data.hex(), expected.hex())
    assert result.symbols["start"] == 0xC000
    assert result.symbols["start.next"] == 0xC009
    assert result.symbols["done"] == 0xC011
    assert result.symbols["table"] == 0xC014
    # Forced addressing and displacement limits.
    forced = assemble(".org $0200\n lda z:$12\n lda a:$12\n", 0x0200)
    assert forced.data == bytes.fromhex("a5 12 ad 12 00")
    error = None
    try:
        assemble(".org $8000\n lda ($10),y\n sta $1234\n bne $81FF\n", 0x8000)
    except AssemblyError as caught:
        error = caught
    assert error and "branch out of range" in str(error)
    # Disassembly round-trips the emitted bytes for documented opcodes.
    decoded = [text for _, _, text in disassemble(expected, 0xC000)]
    assert decoded[:3] == ["lda #$10", "sta $07", "sta $0700"], decoded[:3]
    assert decoded[3] == "ldx #$00", decoded[3]
    assert decoded[4] == "lda $C014,x", decoded[4]
    assert decoded[5] == "beq $C011", decoded[5]
    # Round-trip: reassembling the disassembly reproduces every byte.
    roundtrip = assemble(".org $C000\n" + "\n".join(decoded), 0xC000)
    assert roundtrip.data == expected, roundtrip.data.hex()
    print("PASS: assembler sizing, zero-page shrink, local labels, branches, disassembly")


if __name__ == "__main__":
    self_test()
