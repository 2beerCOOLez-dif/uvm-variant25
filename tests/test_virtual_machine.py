"""Исполнение базовых команд, копирование массива и общая память."""

import json
import unittest
from pathlib import Path

from uvm.assembler import assemble, assemble_file
from uvm.errors import MachineError
from uvm.machine_code import encode_program
from uvm.virtual_machine import VirtualMachine

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def machine_for(commands: list[dict]) -> VirtualMachine:
    """Подготовить машину из JSON-команд через ассемблер этапа 2."""
    return VirtualMachine(encode_program(assemble(json.dumps(commands))))


class VirtualMachineTests(unittest.TestCase):
    """Тесты реального цикла выборки, декодирования и исполнения."""

    def test_initial_registers_and_empty_program(self) -> None:
        """Регистры сброшены; пустой код не исполняет нулевую память."""
        machine = VirtualMachine(b"")
        self.assertEqual(machine.registers, [0] * 128)
        self.assertEqual(machine.run(), 0)
        self.assertEqual(machine.memory.read(0), 0)

    def test_load_constant(self) -> None:
        """Константа C записывается именно в регистр B."""
        machine = machine_for([{"command": "load_const", "B": 3, "C": 358}])
        self.assertEqual(machine.run(), 1)
        self.assertEqual(machine.registers[3], 358)
        self.assertEqual(machine.registers[0], 0)

    def test_read_and_write_memory(self) -> None:
        """Косвенные адреса читаются из регистров согласно спецификации."""
        program = assemble_file(EXAMPLES / "memory_demo.json")
        machine = VirtualMachine(encode_program(program))
        self.assertEqual(machine.run(), 4)
        self.assertEqual(machine.memory.read(400), 358)
        self.assertEqual(machine.registers[2], 358)

    def test_copy_array(self) -> None:
        """Массив 400..402 копируется в 500..502 без изменения источника."""
        machine = VirtualMachine(
            encode_program(assemble_file(EXAMPLES / "copy_array.json"))
        )
        self.assertEqual(machine.run(), 21)
        self.assertEqual(
            machine.memory.snapshot(400, 402), {"400": 10, "401": 20, "402": 30}
        )
        self.assertEqual(
            machine.memory.snapshot(500, 502), {"500": 10, "501": 20, "502": 30}
        )
        self.assertEqual(machine.memory.read(499), 0)
        self.assertEqual(machine.memory.read(503), 0)

    def test_data_reads_instruction_memory(self) -> None:
        """Операция read_mem может читать слово самой машинной команды."""
        machine = machine_for([
            {"command": "load_const", "B": 0, "C": 1},
            {"command": "read_mem", "B": 0, "C": 1},
        ])
        machine.run()
        self.assertEqual(machine.registers[1], 1030)

    def test_write_changes_future_instruction(self) -> None:
        """Выборка команды учитывает предыдущие записи в общую память."""
        machine = machine_for([
            {"command": "load_const", "B": 0, "C": 5},
            {"command": "load_const", "B": 1, "C": 16},
            {"command": "write_mem", "B": 1, "C": 0},
            {"command": "load_const", "B": 2, "C": 99},
            {"command": "load_const", "B": 3, "C": 0},
            {"command": "load_const", "B": 2, "C": 123},
        ])
        machine.run()
        self.assertEqual(machine.memory.read(5), 16)
        self.assertEqual(machine.registers[2], 0)

    def test_invalid_indirect_address(self) -> None:
        """Адрес 2048 допустим как константа, но находится вне памяти УВМ."""
        for command in ["read_mem", "write_mem"]:
            with self.subTest(command=command):
                machine = machine_for([
                    {"command": "load_const", "B": 0, "C": 2048},
                    {"command": command, "B": 0, "C": 0},
                ])
                with self.assertRaisesRegex(MachineError, "Команда 2"):
                    machine.run()

    def test_modulo_execution(self) -> None:
        """Команда mod использует делимое из памяти и делитель из регистра."""
        machine = machine_for([
            {"command": "mod", "B": 0, "C": 1, "D": 400}
        ])
        machine.memory.write(400, 23)
        machine.registers[0] = 5
        self.assertEqual(machine.run(), 1)
        self.assertEqual(machine.registers[1], 3)

    def test_invalid_opcode_in_execution(self) -> None:
        """Ошибка машинного кода содержит номер команды и адрес."""
        machine = VirtualMachine(b"\x02\x00\x00\x00")
        with self.assertRaisesRegex(MachineError, "Команда 1, адрес 0"):
            machine.run()

    def test_stop_after_original_program(self) -> None:
        """Данные за границей загруженного кода не исполняются как команды."""
        machine = machine_for([{"command": "load_const", "B": 0, "C": 7}])
        machine.memory.write(1, 2)
        self.assertEqual(machine.run(), 1)
        with self.assertRaisesRegex(MachineError, "вне программы"):
            machine.step()
