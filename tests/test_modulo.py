"""Вычисление остатка, регистры, границы слов и программа демонстрации."""

import json
import unittest
from pathlib import Path

from uvm.assembler import assemble_file
from uvm.errors import MachineError
from uvm.machine_code import encode_program
from uvm.models import Instruction
from uvm.virtual_machine import VirtualMachine

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def modulo_machine(
    dividend: int, divisor: int, destination: int = 1,
) -> VirtualMachine:
    """Подготовить одну машинную команду и значения ее операндов."""
    instruction = Instruction("mod", 1, 0, destination, 400)
    machine = VirtualMachine(encode_program([instruction]))
    machine.memory.write(400, dividend)
    machine.registers[0] = divisor
    return machine


class ModuloTests(unittest.TestCase):
    """Проверки семантики R[C] = M[D] % R[B] и обработки ошибок."""

    def test_arithmetic_cases(self) -> None:
        """Проверить ноль, равные числа, делимость и меньшее делимое."""
        cases = [
            (23, 5, 3), (20, 5, 0), (3, 5, 3),
            (0, 5, 0), (5, 5, 0), (23, 1, 0),
        ]
        for dividend, divisor, expected in cases:
            with self.subTest(dividend=dividend, divisor=divisor):
                machine = modulo_machine(dividend, divisor)
                self.assertEqual(machine.run(), 1)
                self.assertEqual(machine.registers[1], expected)

    def test_unsigned_word_boundaries(self) -> None:
        """Вычисления сохраняют точность на всей 32-битной области данных."""
        cases = [
            (4294967295, 256, 255),
            (4294967295, 4294967295, 0),
            (4294967294, 4294967295, 4294967294),
        ]
        for dividend, divisor, expected in cases:
            with self.subTest(dividend=dividend, divisor=divisor):
                machine = modulo_machine(dividend, divisor)
                machine.run()
                self.assertEqual(machine.registers[1], expected)

    def test_zero_divisor_preserves_destination(self) -> None:
        """Ошибка деления на ноль не изменяет регистр результата и память."""
        machine = modulo_machine(23, 0)
        machine.registers[1] = 99
        with self.assertRaisesRegex(MachineError, "равен нулю"):
            machine.run()
        self.assertEqual(machine.registers[1], 99)
        self.assertEqual(machine.memory.read(400), 23)
        self.assertEqual(machine.pc, 0)

    def test_destination_can_equal_divisor_register(self) -> None:
        """При B=C делитель считывается до записи результата."""
        machine = modulo_machine(23, 5, destination=0)
        machine.run()
        self.assertEqual(machine.registers[0], 3)

    def test_exact_specification_bytes(self) -> None:
        """Байты задания используют B=46, C=74, D=846 при исполнении."""
        machine = VirtualMachine(bytes.fromhex("71 29 9D 06"))
        machine.memory.write(846, 100)
        machine.registers[46] = 7
        machine.run()
        self.assertEqual(machine.registers[74], 2)
        self.assertEqual(machine.registers[46], 7)
        self.assertEqual(machine.memory.read(846), 100)

    def test_result_is_register_until_stored(self) -> None:
        """mod меняет регистр C, а сохранение в память требует write_mem."""
        machine = modulo_machine(23, 5)
        instruction_word = machine.memory.read(0)
        machine.run()
        self.assertEqual(machine.memory.read(0), instruction_word)
        self.assertEqual(machine.memory.read(400), 23)
        self.assertEqual(machine.memory.read(500), 0)
        self.assertEqual(machine.registers[1], 3)

    def test_last_register_and_memory_address(self) -> None:
        """Команда работает с последними допустимыми регистром и адресом."""
        instruction = Instruction("mod", 1, 127, 127, 2047)
        machine = VirtualMachine(encode_program([instruction]))
        machine.memory.write(2047, 4294967295)
        machine.registers[127] = 256
        machine.run()
        self.assertEqual(machine.registers[127], 255)

    def test_demo_program_stores_results(self) -> None:
        """Вычислить три остатка и сохранить их в ячейки 500..502."""
        machine = VirtualMachine(
            encode_program(assemble_file(EXAMPLES / "mod_demo.json"))
        )
        self.assertEqual(machine.run(), 19)
        expected = json.loads(
            (EXAMPLES / "mod_demo.expected.json").read_text(encoding="utf-8")
        )
        self.assertEqual(machine.memory.snapshot(500, 502), expected["memory"])
        self.assertEqual(
            machine.memory.snapshot(400, 402), {"400": 23, "401": 20, "402": 3}
        )
