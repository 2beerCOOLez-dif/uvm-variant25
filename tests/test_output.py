"""Запись бинарного результата и защита исходной JSON-программы."""

import tempfile
import unittest
from pathlib import Path

from uvm.errors import AssemblerError
from uvm.output import write_binary


class OutputTests(unittest.TestCase):
    """Бинарный результат содержит реальные байты, а не текст листинга."""

    def test_create_output_directory(self) -> None:
        """Вложенная папка результата создается автоматически."""
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "source.json"
            source.write_text("[]", encoding="utf-8")
            output = Path(directory) / "output" / "nested" / "program.bin"
            write_binary(source, output, b"\x18\x98\x05\x00")
            self.assertEqual(output.read_bytes(), b"\x18\x98\x05\x00")
            self.assertEqual(source.read_text(encoding="utf-8"), "[]")

    def test_same_file_is_rejected(self) -> None:
        """Путь исходника нельзя использовать для бинарного результата."""
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "source.json"
            source.write_text("[]", encoding="utf-8")
            with self.assertRaisesRegex(AssemblerError, "должны отличаться"):
                write_binary(source, source, b"\x00\x00\x00\x00")
            self.assertEqual(source.read_text(encoding="utf-8"), "[]")

    def test_directory_output_is_rejected(self) -> None:
        """Путь к каталогу не считается файлом результата."""
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "source.json"
            source.write_text("[]", encoding="utf-8")
            with self.assertRaises(OSError):
                write_binary(source, Path(directory), b"\x00" * 4)
