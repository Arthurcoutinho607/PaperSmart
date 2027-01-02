import pytest

from services.pricing_service import calculate_sale_price


@pytest.mark.parametrize(
    "cost, markup, nearest, truncated, up",
    [
        (199, 3500, 269, 268, 269),
        (201, 3500, 271, 271, 272),
        (101, 5000, 152, 151, 152),
        (1200, 3500, 1620, 1620, 1620),
        (800, 1250, 900, 900, 900),
        (100, 0, 100, 100, 100),
    ],
)
def test_rounding(cost, markup, nearest, truncated, up):
    assert calculate_sale_price(cost, markup) == nearest
    assert calculate_sale_price(cost, markup, rounding="truncate") == truncated
    assert calculate_sale_price(cost, markup, rounding="up") == up


@pytest.mark.parametrize("cost, markup", [(0, 0), (-1, 0), (1, -1)])
def test_invalid_values(cost, markup):
    with pytest.raises(ValueError):
        calculate_sale_price(cost, markup)


@pytest.mark.parametrize("cost, markup", [(1.5, 0), (100, 0.5), (True, 0)])
def test_invalid_types(cost, markup):
    with pytest.raises(TypeError):
        calculate_sale_price(cost, markup)


def test_unknown_rounding():
    with pytest.raises(ValueError):
        calculate_sale_price(199, 3500, rounding="unknown")
