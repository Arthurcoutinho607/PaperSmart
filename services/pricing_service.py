"""Calculate unit prices using integer cents and hundredths of a percent."""

from typing import Literal

Rounding = Literal["nearest", "truncate", "up"]
MARKUP_SCALE = 10_000  # 100.00%


def calculate_sale_price(
    cost_price: int, markup: int, *, rounding: Rounding = "nearest"
) -> int:
    """Return cents, rounding half a cent up in nearest mode."""
    if type(cost_price) is not int or type(markup) is not int:
        raise TypeError("Cost and markup must be integers.")
    if cost_price <= 0 or markup < 0:
        raise ValueError("Cost must be positive and markup cannot be negative.")
    if rounding not in ("nearest", "truncate", "up"):
        raise ValueError("Unknown rounding mode.")

    cents, remainder = divmod(cost_price * (MARKUP_SCALE + markup), MARKUP_SCALE)
    if rounding == "up" and remainder > 0:
        return cents + 1
    if rounding == "nearest" and remainder >= MARKUP_SCALE // 2:
        return cents + 1
    return cents
