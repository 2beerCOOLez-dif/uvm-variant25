"""Проверки машинного кода по независимым байтовым эталонам варианта 25."""

import unittest
from pathlib import Path

from uvm.assembler import assemble_file
from uvm.errors import AssemblerError
from uvm.machine_code import (
    encode_instruction, encode_program, format_machine_code,
)
from uvm.models import Instruction

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
SPECIFICATION_BYTES = bytes.fromhex(
    "18 98 05 00 1E 6B 00 00 73 70 00 00 71 29 9D 06"
)


class MachineCodeTests(unittest.TestCase):
    """Соответствие четырем тестам, разрядности и порядку байтов."""

    def test_load_constant_bytes(self) -> None:
        """Загрузка константы совпадает с 0x18, 0x98, 0x05, 0x00."""
        instruction = Instruction("load_const", 0, 3, 358)
        self.assertEqual(encode_instruction(instruction), b"\x18\x98\x05\x00")

    def test_read_memory_bytes(self) -> None:
        """Чтение памяти совпадает с 0x1E, 0x6B, 0x00, 0x00."""
        instruction = Instruction("read_mem", 6, 99, 26)
        self.assertEqual(encode_instruction(instruction), b"\x1e\x6b\x00\x00")

    def test_write_memory_bytes(self) -> None:
        """Запись памяти совпадает с 0x73, 0x70, 0x00, 0x00."""
        instruction = Instruction("write_mem", 3, 14, 28)
        self.assertEqual(encode_instruction(instruction), b"\x73\x70\x00\x00")

    def test_modulo_bytes(self) -> None:
        """Остаток совпадает с 0x71, 0x29, 0x9D, 0x06."""
        instruction = Instruction("mod", 1, 46, 74, 846)
        self.assertEqual(encode_instruction(instruction), b"\x71\x29\x9d\x06")

    def test_entire_specification(self) -> None:
        """Команды записываются подряд в исходном порядке без разделителей."""
        program = assemble_file(EXAMPLES / "spec_tests.json")
        code = encode_program(program)
        self.assertEqual(code, SPECIFICATION_BYTES)
        self.assertEqual(len(code), 16)

    def test_empty_program(self) -> None:
        """Пустая программа имеет пустое бинарное представление."""
        self.assertEqual(encode_program([]), b"")
        self.assertEqual(format_machine_code(b""), "")

    def test_maximum_values(self) -> None:
        """Старшие разрешенные биты каждого формата сохраняются."""
        cases = [
            (Instruction("load_const", 0, 127, 32767), "F8 FF FF 01"),
            (Instruction("read_mem", 6, 127, 127), "FE FF 01 00"),
            (Instruction("write_mem", 3, 127, 127), "FB FF 01 00"),
            (Instruction("mod", 1, 127, 127, 2047), "F9 FF FF 0F"),
        ]
        for instruction, expected in cases:
            with self.subTest(command=instruction.command):
                self.assertEqual(
                    encode_instruction(instruction), bytes.fromhex(expected)
                )

    def test_field_positions(self) -> None:
        """Единичные значения попадают в биты 3, 10 и 17 соответственно."""
        cases = [
            (Instruction("load_const", 0, 1, 0), "08 00 00 00"),
            (Instruction("load_const", 0, 0, 1), "00 04 00 00"),
            (Instruction("mod", 1, 0, 0, 1), "01 00 02 00"),
        ]
        for instruction, expected in cases:
            with self.subTest(expected=expected):
                self.assertEqual(
                    encode_instruction(instruction), bytes.fromhex(expected)
                )

    def test_unused_bits_are_zero(self) -> None:
        """Зарезервированные старшие биты всех форматов равны нулю."""
        cases = [
            (Instruction("load_const", 0, 127, 32767), 25),
            (Instruction("read_mem", 6, 127, 127), 17),
            (Instruction("write_mem", 3, 127, 127), 17),
            (Instruction("mod", 1, 127, 127, 2047), 28),
        ]
        for instruction, used_bits in cases:
            with self.subTest(command=instruction.command):
                word = int.from_bytes(encode_instruction(instruction), "little")
                self.assertEqual(word >> used_bits, 0)

    def test_invalid_intermediate_fields(self) -> None:
        """Кодировщик также отклоняет вручную созданные неверные команды."""
        cases = [
            Instruction("unknown", 0, 0, 0),
            Instruction("load_const", 6, 0, 0),
            Instruction("load_const", False, 0, 0),
            Instruction("load_const", 0, 128, 0),
            Instruction("load_const", 0, 0, 32768),
            Instruction("load_const", 0, 0, 0, 1),
            Instruction("mod", 1, 0, 0),
        ]
        for instruction in cases:
            with self.subTest(instruction=instruction):
                with self.assertRaises(AssemblerError):
                    encode_instruction(instruction)

    def test_byte_listing(self) -> None:
        """Листинг использует формат байтов, приведенный в спецификации."""
        expected = (EXAMPLES / "spec_tests.bytes.txt").read_text(
            encoding="utf-8"
        )
        self.assertEqual(
            format_machine_code(SPECIFICATION_BYTES) + "\n", expected
        )

    def test_incomplete_instruction_listing(self) -> None:
        """Неполная четырехбайтовая команда не маскируется листингом."""
        for code in [b"\x00", b"\x00\x00", b"\x00" * 5]:
            with self.subTest(code=code):
                with self.assertRaises(AssemblerError):
                    format_machine_code(code)
