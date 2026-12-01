"""Общая память команд и данных с адресацией 32-битных ячеек."""

from .errors import MachineError
from .specification import BYTE_ORDER, INSTRUCTION_SIZE, MEMORY_ADDRESS_BITS

MEMORY_SIZE = 1 << MEMORY_ADDRESS_BITS
FIRST_ADDRESS = 0
ZERO_WORD = 0
BITS_PER_BYTE = 8
WORD_BITS = INSTRUCTION_SIZE * BITS_PER_BYTE
MAX_WORD = (1 << WORD_BITS) - 1
NO_REMAINDER = 0
RANGE_END_OFFSET = 1


def check_address(address: int) -> None:
    """Проверить адрес общей памяти без допуска отрицательной индексации."""
    if type(address) is not int or not FIRST_ADDRESS <= address < MEMORY_SIZE:
        raise MachineError(
            f"Адрес памяти должен быть в диапазоне "
            f"{FIRST_ADDRESS}..{MEMORY_SIZE - RANGE_END_OFFSET}: {address!r}"
        )


def check_range(start: int, end: int) -> None:
    """Проверить включительный диапазон адресов дампа."""
    check_address(start)
    check_address(end)
    if start > end:
        raise MachineError("Начало диапазона дампа не должно превышать конец")


class Memory:
    """2048 общих ячеек для машинных команд и беззнаковых целых данных."""

    def __init__(self) -> None:
        """Заполнить всю память нулями."""
        self._cells = [ZERO_WORD] * MEMORY_SIZE

    def read(self, address: int) -> int:
        """Прочитать ячейку с проверкой адреса."""
        check_address(address)
        return self._cells[address]

    def write(self, address: int, value: int) -> None:
        """Записать беззнаковое 32-битное слово по допустимому адресу."""
        check_address(address)
        if type(value) is not int or not ZERO_WORD <= value <= MAX_WORD:
            raise MachineError(f"Значение памяти должно быть 0..{MAX_WORD}")
        self._cells[address] = value

    def load_program(self, code: bytes) -> int:
        """Сбросить память, загрузить команды с адреса 0 и вернуть их число."""
        if len(code) % INSTRUCTION_SIZE != NO_REMAINDER:
            raise MachineError("Длина бинарной программы должна быть кратна 4")
        count = len(code) // INSTRUCTION_SIZE
        if count > MEMORY_SIZE:
            raise MachineError("Программа не помещается в общую память")
        self._cells[:] = [ZERO_WORD] * MEMORY_SIZE
        for address in range(count):
            offset = address * INSTRUCTION_SIZE
            word = int.from_bytes(
                code[offset:offset + INSTRUCTION_SIZE], byteorder=BYTE_ORDER,
            )
            self.write(address, word)
        return count

    def snapshot(self, start: int, end: int) -> dict[str, int]:
        """Вернуть значения диапазона, включая обе его границы."""
        check_range(start, end)
        return {
            str(address): self.read(address)
            for address in range(start, end + RANGE_END_OFFSET)
        }
