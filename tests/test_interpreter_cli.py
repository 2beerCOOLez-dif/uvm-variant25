"""Запуск интерпретатора, JSON-дампы и ошибки ввода/вывода."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from uvm.assembler import assemble_file
from uvm.machine_code import encode_program

PROJECT_DIRECTORY = Path(__file__).resolve().parents[1]
EXAMPLES = PROJECT_DIRECTORY / "examples"
EXIT_SUCCESS = 0
EXIT_FAILURE = 1
EXIT_ARGUMENT_ERROR = 2


def invoke_interpreter(
    code: bytes | None, start: int = 500, end: int = 502,
    previous_dump: str | None = None,
) -> tuple[subprocess.CompletedProcess, str | None]:
    """Запустить интерпретатор на временном бинарном файле и прочитать дамп."""
    with tempfile.TemporaryDirectory() as directory:
        source = Path(directory) / "программа с пробелами.bin"
        output = Path(directory) / "nested" / "dump.json"
        if code is not None:
            source.write_bytes(code)
        if previous_dump is not None:
            output.parent.mkdir()
            output.write_text(previous_dump, encoding="utf-8")
        result = subprocess.run(
            [sys.executable, "-X", "utf8", "-m", "src.uvm.interpreter",
             "--input", str(source), "--output", str(output),
             "--start", str(start), "--end", str(end)],
            cwd=PROJECT_DIRECTORY, capture_output=True, text=True,
            encoding="utf-8", check=False,
        )
        text = output.read_text(encoding="utf-8") if output.exists() else None
        return result, text


class InterpreterCliTests(unittest.TestCase):
    """Работа интерпретатора через пользовательский интерфейс."""

    def test_array_copy_dump(self) -> None:
        """Результат программы копирования совпадает с независимым эталоном."""
        code = encode_program(assemble_file(EXAMPLES / "copy_array.json"))
        result, text = invoke_interpreter(code)
        self.assertEqual(result.returncode, EXIT_SUCCESS, result.stderr)
        self.assertIn("Выполнено команд: 21", result.stdout)
        expected = json.loads(
            (EXAMPLES / "copy_array.expected.json").read_text(encoding="utf-8")
        )
        self.assertEqual(json.loads(text), expected)

    def test_single_address_dump(self) -> None:
        """Одноэлементный диапазон включает указанный адрес."""
        code = encode_program(assemble_file(EXAMPLES / "memory_demo.json"))
        result, text = invoke_interpreter(code, start=400, end=400)
        self.assertEqual(result.returncode, EXIT_SUCCESS, result.stderr)
        expected = json.loads(
            (EXAMPLES / "memory_demo.expected.json").read_text(encoding="utf-8")
        )
        self.assertEqual(json.loads(text), expected)

    def test_empty_program(self) -> None:
        """Пустой бинарный файл дает нулевой дамп и ноль выполненных команд."""
        result, text = invoke_interpreter(b"", start=0, end=0)
        self.assertEqual(result.returncode, EXIT_SUCCESS, result.stderr)
        self.assertEqual(json.loads(text)["memory"], {"0": 0})
        self.assertIn("Выполнено команд: 0", result.stdout)

    def test_invalid_dump_ranges(self) -> None:
        """Некорректный диапазон не создает файл результата."""
        for start, end in [(-1, 2), (10, 9), (0, 2048)]:
            with self.subTest(start=start, end=end):
                result, text = invoke_interpreter(b"", start=start, end=end)
                self.assertEqual(result.returncode, EXIT_FAILURE)
                self.assertEqual(result.stdout, "")
                self.assertIsNone(text)

    def test_bad_program_preserves_previous_dump(self) -> None:
        """Неверная команда не перезаписывает существующий дамп."""
        result, text = invoke_interpreter(
            b"\x02\x00\x00\x00", previous_dump="previous"
        )
        self.assertEqual(result.returncode, EXIT_FAILURE)
        self.assertEqual(result.stdout, "")
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(text, "previous")

    def test_missing_and_truncated_files(self) -> None:
        """Отсутствующий файл и неполная команда диагностируются."""
        for code in [None, b"\x00"]:
            with self.subTest(code=code):
                result, text = invoke_interpreter(code)
                self.assertEqual(result.returncode, EXIT_FAILURE)
                self.assertNotIn("Traceback", result.stderr)
                self.assertIsNone(text)

    def test_runtime_address_error(self) -> None:
        """При ошибке адреса в ходе исполнения дамп не создается."""
        code = encode_program(assemble_file(EXAMPLES / "invalid_address.json"))
        result, text = invoke_interpreter(code)
        self.assertEqual(result.returncode, EXIT_FAILURE)
        self.assertIn("Команда 2", result.stderr)
        self.assertIn("0..2047", result.stderr)
        self.assertIsNone(text)

    def test_required_arguments(self) -> None:
        """Все четыре обязательных параметра описаны argparse."""
        result = subprocess.run(
            [sys.executable, "-X", "utf8", "-m", "src.uvm.interpreter"],
            cwd=PROJECT_DIRECTORY, capture_output=True, text=True,
            encoding="utf-8", check=False,
        )
        self.assertEqual(result.returncode, EXIT_ARGUMENT_ERROR)
        for name in ["--input", "--output", "--start", "--end"]:
            self.assertIn(name, result.stderr)

    def test_input_cannot_be_dump_path(self) -> None:
        """JSON-дамп не может заменить исходную бинарную программу."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "program.bin"
            path.write_bytes(b"\x00" * 4)
            result = subprocess.run(
                [sys.executable, "-X", "utf8", "-m", "src.uvm.interpreter",
                 "--input", str(path), "--output", str(path),
                 "--start", "0", "--end", "0"],
                cwd=PROJECT_DIRECTORY, capture_output=True, text=True,
                encoding="utf-8", check=False,
            )
            self.assertEqual(result.returncode, EXIT_FAILURE)
            self.assertEqual(path.read_bytes(), b"\x00" * 4)

    def test_modulo_dump(self) -> None:
        """Выполнение mod_demo сохраняет ожидаемые остатки в JSON."""
        code = encode_program(assemble_file(EXAMPLES / "mod_demo.json"))
        result, text = invoke_interpreter(code)
        self.assertEqual(result.returncode, EXIT_SUCCESS, result.stderr)
        self.assertIn("Выполнено команд: 19", result.stdout)
        expected = json.loads(
            (EXAMPLES / "mod_demo.expected.json").read_text(encoding="utf-8")
        )
        self.assertEqual(json.loads(text), expected)

    def test_zero_divisor_does_not_create_dump(self) -> None:
        """Нулевой делитель дает код 1 и диагностику без traceback."""
        code = encode_program(assemble_file(EXAMPLES / "mod_zero.json"))
        result, text = invoke_interpreter(code)
        self.assertEqual(result.returncode, EXIT_FAILURE)
        self.assertEqual(result.stdout, "")
        self.assertIn("Команда 5", result.stderr)
        self.assertIn("равен нулю", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertIsNone(text)

    def test_zero_divisor_preserves_previous_dump(self) -> None:
        """Ошибка вычисления не перезаписывает дамп предыдущего запуска."""
        code = encode_program(assemble_file(EXAMPLES / "mod_zero.json"))
        result, text = invoke_interpreter(code, previous_dump="previous")
        self.assertEqual(result.returncode, EXIT_FAILURE)
        self.assertEqual(text, "previous")
