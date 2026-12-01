"""Упаковка полей команды в четыре байта машинного кода варианта 25."""

from .assembler import FIRST_INSTRUCTION_NUMBER, translate_instruction
from .errors import AssemblerError
from .models import Instruction
from .specification import BYTE_ORDER, COMMANDS, INSTRUCTION_SIZE

NO_REMAINDER = 0


def encode_instruction(instruction: Instruction) -> bytes:
    """Проверить поля и упаковать одну команду в формате little-endian."""
    fields = instruction.as_fields()
    opcode = fields.pop("A")
    source = {"command": instruction.command, **fields}
    validated = translate_instruction(source, FIRST_INSTRUCTION_NUMBER)
    if type(opcode) is not int or opcode != validated.a:
        raise AssemblerError("Код A не соответствует мнемонике команды")
    word = opcode
    for field in COMMANDS[validated.command].operands:
        word |= fields[field.name] << field.offset
    return word.to_bytes(INSTRUCTION_SIZE, byteorder=BYTE_ORDER)


def encode_program(program: list[Instruction]) -> bytes:
    """Последовательно собрать машинные команды без разделителей."""
    return b"".join(encode_instruction(instruction) for instruction in program)


def format_machine_code(code: bytes) -> str:
    """Вывести каждую четырехбайтовую команду отдельной строкой 0xHH."""
    if len(code) % INSTRUCTION_SIZE != NO_REMAINDER:
        raise AssemblerError("Длина машинного кода должна быть кратна 4 байтам")
    return "\n".join(
        ", ".join(
            f"0x{value:02X}" for value in code[index:index + INSTRUCTION_SIZE]
        )
        for index in range(0, len(code), INSTRUCTION_SIZE)
    )
