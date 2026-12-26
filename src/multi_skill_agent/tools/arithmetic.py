"""Restricted arithmetic grammar; no eval, Python AST execution, or names."""

import re
from decimal import Decimal, DecimalException, localcontext

from ..errors import CalculationError

TRANSLATION = str.maketrans(
    "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩٫×÷−٪",
    "01234567890123456789.*/-%",
)
TOKEN = re.compile(r"[0-9]+(?:\.[0-9]+)?|\.[0-9]+|[+*/%()-]")
MAX_MAGNITUDE = Decimal("1e24")
MAX_LENGTH = 256
MAX_DEPTH = 16


def normalize(expression: str) -> str:
    return expression.translate(TRANSLATION).strip()


def looks_like_expression(text: str) -> bool:
    text = normalize(text)
    return bool(text and re.fullmatch(r"[0-9.\s+*/%()\-]+", text))


def _bounded(value: Decimal) -> Decimal:
    if not value.is_finite() or abs(value) > MAX_MAGNITUDE:
        raise CalculationError("Numeric magnitude exceeds supported range.")
    return value


class Parser:
    def __init__(self, expression: str):
        expression = normalize(expression)
        if not expression or len(expression) > MAX_LENGTH:
            raise CalculationError("Empty or excessively long arithmetic expression.")
        self.tokens = []
        pos = 0
        while pos < len(expression):
            if expression[pos].isspace():
                pos += 1
                continue
            match = TOKEN.match(expression, pos)
            if not match:
                raise CalculationError("Unsupported arithmetic syntax.")
            self.tokens.append(match.group())
            pos = match.end()
        if len(self.tokens) > 96:
            raise CalculationError("Arithmetic expression is too complex.")
        self.index = 0

    def peek(self) -> str:
        return self.tokens[self.index] if self.index < len(self.tokens) else ""

    def pop(self) -> str:
        value = self.peek()
        if not value:
            raise CalculationError("Incomplete arithmetic expression.")
        self.index += 1
        return value

    def expr(self, depth: int) -> Decimal:
        value = self.term(depth)
        while self.peek() in ("+", "-"):
            op = self.pop()
            right = self.term(depth)
            value = _bounded(value + right if op == "+" else value - right)
        return value

    def term(self, depth: int) -> Decimal:
        value = self.factor(depth)
        while self.peek() in ("*", "/"):
            op = self.pop()
            right = self.factor(depth)
            if op == "/" and right == 0:
                raise CalculationError("Division by zero.")
            value = _bounded(value * right if op == "*" else value / right)
        return value

    def factor(self, depth: int) -> Decimal:
        if depth > MAX_DEPTH:
            raise CalculationError("Arithmetic nesting exceeds supported depth.")
        tok = self.pop()
        if tok in ("+", "-"):
            value = self.factor(depth + 1)
            return _bounded(value if tok == "+" else -value)
        if tok == "(":
            value = self.expr(depth + 1)
            if self.pop() != ")":
                raise CalculationError("Unbalanced parentheses.")
        elif tok[0].isdigit() or tok.startswith("."):
            if len(tok) > 40:
                raise CalculationError("Numeric literal too long.")
            value = _bounded(Decimal(tok))
        else:
            raise CalculationError("Expected number or parenthesized expression.")
        if self.peek() == "%":
            self.pop()
            value /= Decimal(100)
        return _bounded(value)

    def evaluate(self) -> Decimal:
        value = self.expr(0)
        if self.peek():
            raise CalculationError("Unexpected trailing arithmetic token.")
        return value


def calculate(expression: str) -> str:
    """34 significant digits; percent is postfix /100, not modulo."""
    try:
        with localcontext() as ctx:
            ctx.prec = 34
            result = Parser(expression).evaluate()
            if result == 0:
                return "0"
            # Limit rendered size as well as numeric magnitude.
            if result.adjusted() < -100:
                raise CalculationError("Numeric result too small to display safely.")
            rendered = format(result, "f")
            return rendered.rstrip("0").rstrip(".") if "." in rendered else rendered
    except DecimalException:
        raise CalculationError("Unsupported decimal computation.") from None
