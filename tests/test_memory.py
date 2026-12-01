"""Границы общей памяти, загрузка кода и диапазоны снимка."""

import unittest

from uvm.errors import MachineError
from uvm.memory import Memory


class MemoryTests(unittest.TestCase):
    """Проверки 2048 беззнаковых 32-битных ячеек."""

    def test_initial_zeroes_and_boundaries(self) -> None:
        """Обе крайние ячейки изначально нулевые и доступны для записи."""
        memory = Memory()
        self.assertEqual(memory.read(0), 0)
        self.assertEqual(memory.read(2047), 0)
        memory.write(0, 1)
        memory.write(2047, 4294967295)
        self.assertEqual(memory.read(0), 1)
        self.assertEqual(memory.read(2047), 4294967295)

    def test_invalid_addresses(self) -> None:
        """Отрицательные, слишком большие и нецелые адреса запрещены."""
        memory = Memory()
        for address in [-1, 2048, True, 1.0, "1"]:
            with self.subTest(address=address):
                with self.assertRaises(MachineError):
                    memory.read(address)
                with self.assertRaises(MachineError):
                    memory.write(address, 0)

    def test_invalid_words(self) -> None:
        """В ячейке хранится целое значение от 0 до 2**32-1."""
        memory = Memory()
        for value in [-1, 4294967296, True, 1.0, "1"]:
            with self.subTest(value=value):
                with self.assertRaises(MachineError):
                    memory.write(0, value)

    def test_load_program_into_data_memory(self) -> None:
        """Код загружается в ту память, которая доступна для данных."""
        memory = Memory()
        count = memory.load_program(bytes.fromhex("18 98 05 00 73 70 00 00"))
        self.assertEqual(count, 2)
        self.assertEqual(memory.read(0), 366616)
        self.assertEqual(memory.read(1), 28787)
        self.assertEqual(memory.read(2), 0)

    def test_reload_resets_memory(self) -> None:
        """Повторная загрузка не оставляет данные предыдущего запуска."""
        memory = Memory()
        memory.write(400, 99)
        self.assertEqual(memory.load_program(b""), 0)
        self.assertEqual(memory.read(400), 0)

    def test_incomplete_program(self) -> None:
        """Бинарный файл не может завершаться частью команды."""
        with self.assertRaisesRegex(MachineError, "кратна 4"):
            Memory().load_program(b"\x00" * 5)

    def test_program_capacity(self) -> None:
        """Допускается полный объем памяти, превышение диагностируется."""
        self.assertEqual(Memory().load_program(b"\x00" * 8192), 2048)
        with self.assertRaisesRegex(MachineError, "не помещается"):
            Memory().load_program(b"\x00" * 8196)

    def test_inclusive_snapshot(self) -> None:
        """В снимок входят обе границы, включая одноэлементный диапазон."""
        memory = Memory()
        memory.write(500, 10)
        memory.write(502, 30)
        self.assertEqual(
            memory.snapshot(500, 502), {"500": 10, "501": 0, "502": 30}
        )
        self.assertEqual(memory.snapshot(502, 502), {"502": 30})

    def test_invalid_snapshot_range(self) -> None:
        """Дамп не допускает обратный порядок и адреса вне памяти."""
        for start, end in [(502, 500), (-1, 2), (0, 2048)]:
            with self.subTest(start=start, end=end):
                with self.assertRaises(MachineError):
                    Memory().snapshot(start, end)
