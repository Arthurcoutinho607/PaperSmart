import re
from dataclasses import dataclass


@dataclass
class Line:
    quantity: int
    description: str


def parse_list(text: str) -> list[Line]:
    """Accept one quantity and one description per nonempty line."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not 1 <= len(lines) <= 100 or len(text) > 12000:
        raise ValueError("Informe de 1 a 100 itens e até 12.000 caracteres.")
    result = []
    for number, line in enumerate(lines, 1):
        match = re.fullmatch(r"([0-9]{1,3})(?:\s*[xX]\s+|\s+)(.{1,120})", line)
        if not match or not int(match[1]) or not any(c.isalpha() for c in match[2]):
            raise ValueError(
                f"Confira o item {number}. Use de 1 a 999 unidades e uma descrição de até 120 caracteres. Exemplo: 2 lápis HB."
            )
        result.append(Line(int(match[1]), match[2].strip()))
    return result
