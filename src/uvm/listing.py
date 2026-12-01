"""Текстовое представление полей команд для тестового режима этапа 1."""

from .models import Instruction


def format_instruction(instruction: Instruction) -> str:
    """Вывести поля одной команды в формате A=..., B=..., C=...."""
    return ", ".join(
        f"{name}={value}" for name, value in instruction.as_fields().items()
    )


def format_program(program: list[Instruction]) -> str:
    """Сформировать листинг всей программы с сохранением порядка команд."""
    return "\n".join(format_instruction(instruction) for instruction in program)
