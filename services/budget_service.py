from collections import Counter
from .list_parser import parse_list
from .product_matcher import candidates


def review(text, products, form=None):
    """Rebuild each line from trusted catalog data on every submission."""
    rows = []
    used = Counter()
    for index, line in enumerate(parse_list(text)):
        options = candidates(line.description, products)
        available = [p for p in options if p["stock"] >= line.quantity]
        choice = str(available[0]["id"]) if len(available) == 1 else ""
        if form is not None:
            choice = form.get(f"item{index}", "")
        selected = next((p for p in available if str(p["id"]) == choice), None)
        error = ""
        if selected:
            used[selected["id"]] += line.quantity
            if used[selected["id"]] > selected["stock"]:
                error = "A soma das linhas ultrapassa o estoque."
        elif choice != "skip":
            error = (
                "Escolha uma opção."
                if available
                else "Estoque insuficiente." if options else "Sem correspondência."
            )
        rows.append(
            dict(
                description=line.description,
                quantity=line.quantity,
                options=options,
                choice=choice,
                product=selected,
                error=error,
                amount=selected["price"] * line.quantity if selected else 0,
            )
        )
    return rows


def money(cents: int) -> str:
    return f"R$ {cents // 100:,}".replace(",", ".") + f",{cents % 100:02d}"
