"""Внутреннее представление разобранной команды УВМ."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Instruction:
    """Неизменяемая команда с мнемоникой и полями из спецификации."""

    command: str
    a: int
    b: int
    c: int
    d: int | None = None

    def as_fields(self) -> dict[str, int]:
        """Вернуть поля в порядке A, B, C и, при наличии, D."""
        fields = {"A": self.a, "B": self.b, "C": self.c}
        if self.d is not None:
            fields["D"] = self.d
        return fields
