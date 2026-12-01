"""Перевод JSON-программы в список объектов Instruction."""

from pathlib import Path

from .errors import AssemblerError
from .json_source import read_json
from .models import Instruction
from .specification import COMMANDS, MIN_FIELD_VALUE, CommandSpec, FieldSpec

FIRST_INSTRUCTION_NUMBER = 1


def get_specification(item: object, number: int) -> CommandSpec:
    """Проверить форму команды и найти описание ее мнемоники."""
    if not isinstance(item, dict):
        raise AssemblerError(f"Команда {number}: требуется объект JSON")
    name = item.get("command")
    if not isinstance(name, str) or name not in COMMANDS:
        raise AssemblerError(f"Команда {number}: неизвестная команда {name!r}")
    return COMMANDS[name]


def validate_keys(item: dict, spec: CommandSpec, number: int) -> None:
    """Запретить отсутствующие и лишние поля исходной команды."""
    expected = {"command", *(field.name for field in spec.operands)}
    missing = expected - item.keys()
    extra = item.keys() - expected
    if missing:
        raise AssemblerError(
            f"Команда {number}: отсутствуют поля {', '.join(sorted(missing))}"
        )
    if extra:
        raise AssemblerError(
            f"Команда {number}: лишние поля {', '.join(sorted(extra))}"
        )


def read_operand(item: dict, field: FieldSpec, number: int) -> int:
    """Прочитать целое беззнаковое поле с учетом его разрядности."""
    value = item[field.name]
    if type(value) is not int:
        raise AssemblerError(
            f"Команда {number}: поле {field.name} должно быть целым числом"
        )
    if not MIN_FIELD_VALUE <= value <= field.maximum:
        raise AssemblerError(
            f"Команда {number}: поле {field.name} должно быть в диапазоне "
            f"{MIN_FIELD_VALUE}..{field.maximum}"
        )
    return value


def translate_instruction(item: object, number: int) -> Instruction:
    """Выбрать код операции и проверить все операнды одной команды."""
    spec = get_specification(item, number)
    validate_keys(item, spec, number)
    operands = {
        field.name: read_operand(item, field, number)
        for field in spec.operands
    }
    return Instruction(
        command=spec.name, a=spec.opcode, b=operands["B"],
        c=operands["C"], d=operands.get("D"),
    )


def assemble(source: str) -> list[Instruction]:
    """Проверить всю программу и вернуть ее промежуточное представление."""
    items = read_json(source)
    return [
        translate_instruction(item, number)
        for number, item in enumerate(items, start=FIRST_INSTRUCTION_NUMBER)
    ]


def assemble_file(path: Path) -> list[Instruction]:
    """Прочитать программу UTF-8, включая файлы Windows с BOM."""
    try:
        source = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as error:
        raise AssemblerError(f"Не удалось прочитать {path}: {error}") from error
    return assemble(source)
