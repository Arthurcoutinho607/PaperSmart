import re
import unicodedata

ALIASES = dict(
    zip(
        "cadernos folhas fls fl borrachas brancas colas tesouras reguas canetas pastas lapis apontadores azuis roxas".split(),
        "caderno folha folha folha borracha branca cola tesoura regua caneta pasta lapis apontador azul roxa".split(),
    )
)


def tokens(text: str) -> set[str]:
    plain = unicodedata.normalize("NFD", text.casefold())
    plain = "".join(c for c in plain if not unicodedata.combining(c))
    plain = re.sub(r"(\d)(g|cm|ml)\b", r"\1 \2", plain)
    words = re.findall(r"[a-z0-9]+", plain)
    return {ALIASES.get(word, word) for word in words if word not in {"de", "com"}}


def candidates(description: str, products: list[dict]) -> list[dict]:
    """Require all requested tokens, including sizes and colors."""
    required = tokens(description)
    return [p for p in products if required and required <= tokens(p["name"])]
