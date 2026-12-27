"""Bounded exact arithmetic with an independent decimal verification pass."""

import ast
import json
import os
import re
import tempfile
from decimal import Decimal, DivisionByZero, InvalidOperation, localcontext
from datetime import datetime, timezone
from fractions import Fraction
from uuid import uuid4

from riko.config import ROOT

_OPERATORS = (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow)
_MAX_BITS = 2048


def _tree(expression):
    if not isinstance(expression, str) or not 1 <= len(expression.strip()) <= 160:
        raise ValueError("Enter an arithmetic expression under 161 characters.")
    if not re.fullmatch(r"[0-9eE.()+*/\- \t]+", expression):
        raise ValueError("Use numbers, parentheses, +, -, *, /, or ** only.")
    nesting = 0
    for character in expression:
        nesting += (character == "(") - (character == ")")
        if nesting > 20:
            raise ValueError("The expression is too deeply nested.")
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        raise ValueError("The expression has invalid syntax.") from exc
    if sum(1 for _ in ast.walk(tree)) > 64:
        raise ValueError("The expression is too complex.")
    return tree


def _number(node, source):
    if not isinstance(node.value, (int, float)) or isinstance(node.value, bool):
        raise ValueError("Only finite decimal numbers are supported.")
    token = ast.get_source_segment(source, node)
    if token is None or len(token) > 32:
        raise ValueError("A number is too long.")
    try:
        number = Decimal(token)
    except InvalidOperation as exc:
        raise ValueError("Invalid number.") from exc
    if not number.is_finite() or abs(number.as_tuple().exponent) > 24 or abs(number.adjusted()) > 24:
        raise ValueError("A number is outside the supported range.")
    return number


def _evaluate(node, source, exact, depth=0):
    if depth > 20:
        raise ValueError("The expression is too deeply nested.")
    if isinstance(node, ast.Expression):
        return _evaluate(node.body, source, exact, depth + 1)
    if isinstance(node, ast.Constant):
        number = _number(node, source)
        return Fraction(number) if exact else number
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        value = _evaluate(node.operand, source, exact, depth + 1)
        return -value if isinstance(node.op, ast.USub) else value
    if not isinstance(node, ast.BinOp) or not isinstance(node.op, _OPERATORS):
        raise ValueError("This expression uses an unsupported operation.")
    left = _evaluate(node.left, source, exact, depth + 1)
    right = _evaluate(node.right, source, exact, depth + 1)
    try:
        if isinstance(node.op, ast.Add):
            value = left + right
        elif isinstance(node.op, ast.Sub):
            value = left - right
        elif isinstance(node.op, ast.Mult):
            value = left * right
        elif isinstance(node.op, ast.Div):
            value = left / right
        else:
            if right != int(right) or abs(right) > 12:
                raise ValueError("Powers require a whole-number exponent from -12 to 12.")
            value = left ** int(right)
    except (ZeroDivisionError, DivisionByZero, InvalidOperation) as exc:
        raise ValueError("Division by zero or undefined arithmetic.") from exc
    if exact and max(value.numerator.bit_length(), value.denominator.bit_length()) > _MAX_BITS:
        raise ValueError("The exact result is too large.")
    if not exact and not value.is_finite():
        raise ValueError("The decimal result is not finite.")
    return value


def calculate(expression):
    """Return an inspectable calculation; never evaluate executable Python code."""
    expression = expression.strip() if isinstance(expression, str) else expression
    tree = _tree(expression)
    exact = _evaluate(tree, expression, True)
    with localcontext() as ctx:
        ctx.prec = 70
        decimal_pass = _evaluate(tree, expression, False)
        expected = Decimal(exact.numerator) / Decimal(exact.denominator)
        tolerance = max(Decimal(1), abs(expected)) * Decimal("1e-60")
        verified = abs(decimal_pass - expected) <= tolerance
        with localcontext() as display:
            display.prec = 20
            approximate = str(Decimal(exact.numerator) / Decimal(exact.denominator))
    if not verified:
        raise ValueError("Independent decimal verification disagreed; no result was accepted.")
    rational = str(exact.numerator) if exact.denominator == 1 else f"{exact.numerator}/{exact.denominator}"
    return {
        "expression": expression,
        "method": "Exact rational arithmetic; independently checked with 70-digit decimal arithmetic",
        "exact": rational,
        "approximate": approximate,
        "verified": True,
        "limitations": "Arithmetic only; no variables, units, functions, complex numbers, or floating-point error analysis.",
    }


def save(expression):
    """Save only an explicitly requested, freshly verified result on this PC."""
    report = calculate(expression)
    folder = ROOT / ".riruru" / "math-exports"
    folder.mkdir(parents=True, exist_ok=True)
    name = datetime.now(timezone.utc).strftime("math-%Y%m%d-%H%M%S-") + uuid4().hex[:8] + ".json"
    target = folder / name
    temporary = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=folder, suffix=".tmp", delete=False) as stream:
            temporary = stream.name
            json.dump(report, stream, indent=2, ensure_ascii=False)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, target)
    finally:
        if temporary is not None and os.path.exists(temporary):
            os.unlink(temporary)
    return {"path": str(target), "report": report}


def reply(text):
    match = re.fullmatch(r"(?:calculate|compute)\s+(.+)", text.strip(), re.I | re.S)
    if not match:
        return None
    try:
        result = calculate(match[1])
    except ValueError as exc:
        return f"I couldn't calculate that: {exc}"
    return (f"{result['expression']} = {result['exact']} (about {result['approximate']}). "
            "Verified with an independent decimal calculation. " + result["limitations"])
