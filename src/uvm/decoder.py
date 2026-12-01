"""Восстановление промежуточного представления из машинной команды."""

from .errors import MachineError
from .models import Instruction
from .specification import BYTE_ORDER, COMMANDS, INSTRUCTION_SIZE, OPCODE_BITS

OPCODE_MASK = (1 << OPCODE_BITS) - 1
COMMANDS_BY_OPCODE = {spec.opcode: spec for spec in COMMANDS.values()}


def decode_instruction(code: bytes) -> Instruction:
    """Декодировать четыре байта, проверив код операции и резервные биты."""
    if len(code) != INSTRUCTION_SIZE:
        raise MachineError("Машинная команда должна содержать ровно 4 байта")
    word = int.from_bytes(code, byteorder=BYTE_ORDER)
    opcode = word & OPCODE_MASK
    spec = COMMANDS_BY_OPCODE.get(opcode)
    if spec is None:
        raise MachineError(f"Неизвестный код операции A={opcode}")
    fields = {}
    used_mask = OPCODE_MASK
    for field in spec.operands:
        fields[field.name] = (word >> field.offset) & field.maximum
        used_mask |= field.maximum << field.offset
    if word & ~used_mask:
        raise MachineError("Ненулевые резервные биты машинной команды")
    return Instruction(
        command=spec.name, a=opcode, b=fields["B"], c=fields["C"],
        d=fields.get("D"),
    )
