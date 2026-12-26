import pytest

from multi_skill_agent.errors import CalculationError
from multi_skill_agent.tools.arithmetic import calculate, looks_like_expression


@pytest.mark.parametrize(
    ("expression", "expected"),
    [
        ("2+3*4", "14"),
        ("(2+3)*4", "20"),
        ("-12/4", "-3"),
        ("0.1+0.2", "0.3"),
        ("۱۵٪ × ۲۴۰", "36"),
        ("١٢٫٥ + ۷٫۵", "20"),
        ("۲۵÷۵", "5"),
        ("3 - -2", "5"),
        (".5*8", "4"),
        ("-0", "0"),
        ("1/3", "0.3333333333333333333333333333333333"),
        ("(1+2)% * 100", "3"),
        ("۰٫۲۵ × ۸", "2"),
    ],
)
def test_valid(expression, expected):
    assert calculate(expression) == expected


@pytest.mark.parametrize(
    "expression",
    [
        "1/0",
        "2**100000",
        "import os",
        "__import__('os')",
        "abs(1)",
        "x.y",
        "2 // 3",
        "2%2",
        "1 +",
        "(2+3",
        "2 3",
        "1;2",
        "NaN",
        "1e10",
        "9" * 60,
        "(" * 40 + "1" + ")" * 40,
        "1+" * 100 + "1",
        "9999999999999999999999999",
        "1,000 + 2",
        "2%%",
        "",
        "2=3",
    ],
)
def test_reject(expression):
    with pytest.raises(CalculationError):
        calculate(expression)


def test_expression_detection():
    assert looks_like_expression("۱۲×۴")
    assert not looks_like_expression("Translate 12×4")
