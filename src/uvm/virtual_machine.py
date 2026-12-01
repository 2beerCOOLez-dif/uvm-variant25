"""Исполнение команд УВМ в общей памяти, включая взятие остатка."""

from .decoder import decode_instruction
from .errors import MachineError
from .memory import FIRST_ADDRESS, ZERO_WORD, Memory
from .models import Instruction
from .specification import BYTE_ORDER, INSTRUCTION_SIZE, REGISTER_BITS

REGISTER_COUNT = 1 << REGISTER_BITS
NEXT_COMMAND = 1
FIRST_COMMAND_NUMBER = 1


class VirtualMachine:
    """128 регистров, общая память и счетчик команд с адресацией ячеек."""

    def __init__(self, code: bytes) -> None:
        """Инициализировать регистры и загрузить машинный код в общую память."""
        self.memory = Memory()
        self.program_size = self.memory.load_program(code)
        self.registers = [ZERO_WORD] * REGISTER_COUNT
        self.pc = FIRST_ADDRESS

    def run(self) -> int:
        """Выполнять команды до конца исходного кода и вернуть их число."""
        while self.pc < self.program_size:
            self.step()
        return self.pc

    def step(self) -> None:
        """Прочитать текущую команду из общей памяти и выполнить один шаг."""
        if not FIRST_ADDRESS <= self.pc < self.program_size:
            raise MachineError("Счетчик команд находится вне программы")
        try:
            word = self.memory.read(self.pc)
            instruction = decode_instruction(
                word.to_bytes(INSTRUCTION_SIZE, byteorder=BYTE_ORDER)
            )
            self.execute(instruction)
        except MachineError as error:
            raise MachineError(
                f"Команда {self.pc + FIRST_COMMAND_NUMBER}, "
                f"адрес {self.pc}: {error}"
            ) from error
        self.pc += NEXT_COMMAND

    def execute(self, instruction: Instruction) -> None:
        """Выбрать обработчик одной из четырех операций спецификации."""
        handlers = {
            "load_const": self.load_constant,
            "read_mem": self.read_memory,
            "write_mem": self.write_memory,
            "mod": self.modulo,
        }
        handler = handlers.get(instruction.command)
        if handler is None:
            raise MachineError(
                f"Неизвестная команда исполнения: {instruction.command}"
            )
        handler(instruction)

    def load_constant(self, instruction: Instruction) -> None:
        """Выполнить R[B] = C."""
        self.registers[instruction.b] = instruction.c

    def read_memory(self, instruction: Instruction) -> None:
        """Выполнить R[C] = M[R[B]] с проверкой адреса памяти."""
        address = self.registers[instruction.b]
        self.registers[instruction.c] = self.memory.read(address)

    def write_memory(self, instruction: Instruction) -> None:
        """Выполнить M[R[C]] = R[B] с проверкой адреса и значения."""
        address = self.registers[instruction.c]
        self.memory.write(address, self.registers[instruction.b])

    def modulo(self, instruction: Instruction) -> None:
        """Выполнить R[C] = M[D] % R[B], запретив нулевой делитель."""
        dividend = self.memory.read(instruction.d)
        divisor = self.registers[instruction.b]
        if divisor == ZERO_WORD:
            raise MachineError("Делитель команды mod равен нулю")
        self.registers[instruction.c] = dividend % divisor
