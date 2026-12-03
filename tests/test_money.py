"""Pruebas del módulo de dinero (centavos enteros)."""

import pytest

from pos.domain.money import (
    MoneyError,
    compute_change,
    format_money,
    from_cents,
    normalize_cents,
    subtract,
    to_cents,
)


def test_to_cents_converts_decimals():
    assert to_cents("12.34") == 1234
    assert to_cents(12.34) == 1234
    assert to_cents(0) == 0


def test_to_cents_rounds_half_up():
    assert to_cents("1.005") == 101
    assert to_cents("1.004") == 100


def test_to_cents_rejects_negative():
    with pytest.raises(MoneyError):
        to_cents("-1.00")


def test_to_cents_rejects_garbage():
    with pytest.raises(MoneyError):
        to_cents("abc")


def test_from_cents_returns_two_decimals():
    result = from_cents(1234)
    assert str(result) == "12.34"


def test_format_money_groups_thousands():
    assert format_money(1234567) == "MXN $12,345.67"
    assert format_money(0) == "MXN $0.00"


def test_normalize_cents():
    assert normalize_cents(500) == 500
    with pytest.raises(MoneyError):
        normalize_cents(-1)


def test_subtract_guards_negative():
    assert subtract(1000, 400) == 600
    with pytest.raises(MoneyError):
        subtract(400, 1000)


def test_compute_change():
    assert compute_change(2000, 1234) == 766
    with pytest.raises(MoneyError):
        compute_change(100, 200)
