"""Декодирование байтов спецификации обратно в поля команд."""

import unittest

from uvm.decoder import decode_instruction
from uvm.errors import MachineError


class DecoderTests(unittest.TestCase):
    """Независимые эталоны четырех операций и ошибки машинного кода."""

    def test_specification_bytes(self) -> None:
        """Поля всех четырех тестов восстанавливаются без изменений."""
        cases = [
            ("18 98 05 00", {"A": 0, "B": 3, "C": 358}),
            ("1E 6B 00 00", {"A": 6, "B": 99, "C": 26}),
            ("73 70 00 00", {"A": 3, "B": 14, "C": 28}),
            ("71 29 9D 06", {"A": 1, "B": 46, "C": 74, "D": 846}),
        ]
        for code, expected in cases:
            with self.subTest(code=code):
                result = decode_instruction(bytes.fromhex(code))
                self.assertEqual(result.as_fields(), expected)

    def test_maximum_operands(self) -> None:
        """Старшие разрешенные биты полей декодируются корректно."""
        cases = [
            ("F8 FF FF 01", {"A": 0, "B": 127, "C": 32767}),
            ("FE FF 01 00", {"A": 6, "B": 127, "C": 127}),
            ("FB FF 01 00", {"A": 3, "B": 127, "C": 127}),
            ("F9 FF FF 0F", {"A": 1, "B": 127, "C": 127, "D": 2047}),
        ]
        for code, expected in cases:
            with self.subTest(code=code):
                self.assertEqual(
                    decode_instruction(bytes.fromhex(code)).as_fields(),
                    expected,
                )

    def test_instruction_size(self) -> None:
        """Декодер принимает ровно четыре байта."""
        for code in [b"", b"\x00", b"\x00" * 3, b"\x00" * 5]:
            with self.subTest(code=code):
                with self.assertRaises(MachineError):
                    decode_instruction(code)

    def test_unknown_opcode(self) -> None:
        """Неописанные коды операции не выполняются как другая команда."""
        for opcode in [2, 4, 5, 7]:
            with self.subTest(opcode=opcode):
                with self.assertRaisesRegex(MachineError, "Неизвестный код"):
                    decode_instruction(bytes([opcode, 0, 0, 0]))

    def test_nonzero_reserved_bits(self) -> None:
        """Зарезервированные старшие биты должны быть нулевыми."""
        for word in [0x02000000, 0x00020006, 0x00020003, 0x10000001]:
            with self.subTest(word=word):
                with self.assertRaisesRegex(MachineError, "резервные биты"):
                    decode_instruction(word.to_bytes(4, "little"))
