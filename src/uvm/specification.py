"""Коды операций и разрядность полей команд варианта 25."""

from dataclasses import dataclass

REGISTER_BITS = 7
CONSTANT_BITS = 15
MEMORY_ADDRESS_BITS = 11
MIN_FIELD_VALUE = 0
LOAD_CONST_OPCODE = 0
READ_MEM_OPCODE = 6
WRITE_MEM_OPCODE = 3
MOD_OPCODE = 1


@dataclass(frozen=True)
class FieldSpec:
    """Имя операнда и количество выделенных ему битов."""

    name: str
    width: int

    @property
    def maximum(self) -> int:
        """Вычислить максимальное беззнаковое значение поля."""
        return (1 << self.width) - 1


@dataclass(frozen=True)
class CommandSpec:
    """Мнемоника, код операции и упорядоченная схема операндов."""

    name: str
    opcode: int
    operands: tuple[FieldSpec, ...]


REGISTER_B = FieldSpec("B", REGISTER_BITS)
REGISTER_C = FieldSpec("C", REGISTER_BITS)
CONSTANT_C = FieldSpec("C", CONSTANT_BITS)
ADDRESS_D = FieldSpec("D", MEMORY_ADDRESS_BITS)
COMMANDS = {
    spec.name: spec for spec in (
        CommandSpec("load_const", LOAD_CONST_OPCODE, (REGISTER_B, CONSTANT_C)),
        CommandSpec("read_mem", READ_MEM_OPCODE, (REGISTER_B, REGISTER_C)),
        CommandSpec("write_mem", WRITE_MEM_OPCODE, (REGISTER_B, REGISTER_C)),
        CommandSpec("mod", MOD_OPCODE, (REGISTER_B, REGISTER_C, ADDRESS_D)),
    )
}
