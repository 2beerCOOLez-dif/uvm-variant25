"""Интеграционные тесты CLI, бинарного файла и байтового листинга этапа 2."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_DIRECTORY = Path(__file__).resolve().parents[1]
VALID_SOURCE = '[{"command":"load_const", "B":3, "C":358}]'
EXIT_SUCCESS = 0
EXIT_FAILURE = 1
EXIT_ARGUMENT_ERROR = 2


def invoke_cli(
    source: str | None, test_mode: bool = True,
    previous_output: bytes | None = None,
) -> tuple[subprocess.CompletedProcess, bytes | None]:
    """Запустить модуль на временных файлах и прочитать выходной файл."""
    with tempfile.TemporaryDirectory() as directory:
        input_path = Path(directory) / "программа с пробелами.json"
        output_path = Path(directory) / "program.bin"
        if source is not None:
            input_path.write_text(source, encoding="utf-8")
        if previous_output is not None:
            output_path.write_bytes(previous_output)
        arguments = ["--input", str(input_path), "--output", str(output_path)]
        if test_mode:
            arguments.append("--test")
        result = subprocess.run(
            [sys.executable, "-X", "utf8", "-m", "src.uvm", *arguments],
            cwd=PROJECT_DIRECTORY, capture_output=True, text=True,
            encoding="utf-8", check=False,
        )
        output = output_path.read_bytes() if output_path.exists() else None
        return result, output


class CliTests(unittest.TestCase):
    """Реальный запуск ассемблера из корня проекта."""

    def test_test_mode(self) -> None:
        """В stdout выводятся количество команд и байты машинного кода."""
        result, output = invoke_cli(VALID_SOURCE)
        self.assertEqual(result.returncode, EXIT_SUCCESS, result.stderr)
        self.assertEqual(
            result.stdout, "Ассемблировано команд: 1\n0x18, 0x98, 0x05, 0x00\n"
        )
        self.assertEqual(result.stderr, "")
        self.assertEqual(output, b"\x18\x98\x05\x00")

    def test_full_specification(self) -> None:
        """CLI воспроизводит все четыре теста варианта 25."""
        examples = PROJECT_DIRECTORY / "examples"
        result, _ = invoke_cli(
            (examples / "spec_tests.json").read_text(encoding="utf-8")
        )
        expected = (examples / "spec_tests.bytes.txt").read_text(
            encoding="utf-8"
        )
        self.assertEqual(result.returncode, EXIT_SUCCESS, result.stderr)
        self.assertEqual(result.stdout, "Ассемблировано команд: 4\n" + expected)

    def test_normal_mode(self) -> None:
        """Без --test печатается только число команд, бинарный файл пишется."""
        result, output = invoke_cli(VALID_SOURCE, test_mode=False)
        self.assertEqual(result.returncode, EXIT_SUCCESS)
        self.assertEqual(result.stdout, "Ассемблировано команд: 1\n")
        self.assertEqual(output, b"\x18\x98\x05\x00")

    def test_invalid_program(self) -> None:
        """Неверный операнд дает ненулевой код и сообщение в stderr."""
        source = '[{"command":"load_const", "B":128, "C":1}]'
        result, output = invoke_cli(source)
        self.assertEqual(result.returncode, EXIT_FAILURE)
        self.assertEqual(result.stdout, "")
        self.assertIn("0..127", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertIsNone(output)

    def test_failure_does_not_print_partial_listing(self) -> None:
        """При ошибке второй команды первая тоже не выводится."""
        source = '[{"command":"load_const", "B":0, "C":1}, {}]'
        result, _ = invoke_cli(source)
        self.assertEqual(result.returncode, EXIT_FAILURE)
        self.assertEqual(result.stdout, "")
        self.assertIn("Команда 2", result.stderr)

    def test_success_replaces_existing_output(self) -> None:
        """При успешном ассемблировании файл заменяется машинным кодом."""
        result, output = invoke_cli(VALID_SOURCE, previous_output=b"original")
        self.assertEqual(result.returncode, EXIT_SUCCESS)
        self.assertEqual(output, b"\x18\x98\x05\x00")

    def test_missing_input_file(self) -> None:
        """Ошибка чтения файла не сопровождается traceback."""
        result, _ = invoke_cli(None)
        self.assertEqual(result.returncode, EXIT_FAILURE)
        self.assertIn("Не удалось прочитать", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_empty_program(self) -> None:
        """Пустая программа создает пустой файл и сообщает ноль команд."""
        result, output = invoke_cli("[]")
        self.assertEqual(result.returncode, EXIT_SUCCESS)
        self.assertEqual(result.stdout, "Ассемблировано команд: 0\n")
        self.assertEqual(output, b"")

    def test_help(self) -> None:
        """Справка описывает все три параметра без запуска трансляции."""
        result = subprocess.run(
            [sys.executable, "-X", "utf8", "-m", "src.uvm", "--help"],
            cwd=PROJECT_DIRECTORY, capture_output=True, text=True,
            encoding="utf-8", check=False,
        )
        self.assertEqual(result.returncode, EXIT_SUCCESS)
        for option in ["--input", "--output", "--test"]:
            self.assertIn(option, result.stdout)

    def test_input_and_output_are_required(self) -> None:
        """Без путей к исходнику и результату argparse возвращает код 2."""
        result = subprocess.run(
            [sys.executable, "-X", "utf8", "-m", "src.uvm", "--test"],
            cwd=PROJECT_DIRECTORY, capture_output=True, text=True,
            encoding="utf-8", check=False,
        )
        self.assertEqual(result.returncode, EXIT_ARGUMENT_ERROR)
        self.assertIn("--input", result.stderr)
        self.assertIn("--output", result.stderr)

    def test_invalid_source_preserves_previous_output(self) -> None:
        """Ошибка исходника не уничтожает ранее полученный бинарный файл."""
        result, output = invoke_cli("[{]", previous_output=b"original")
        self.assertEqual(result.returncode, EXIT_FAILURE)
        self.assertEqual(result.stdout, "")
        self.assertEqual(output, b"original")

    def test_same_input_and_output(self) -> None:
        """CLI не перезаписывает JSON бинарным кодом при совпадении путей."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "program.json"
            path.write_text(VALID_SOURCE, encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-X", "utf8", "-m", "src.uvm",
                 "--input", str(path), "--output", str(path)],
                cwd=PROJECT_DIRECTORY, capture_output=True, text=True,
                encoding="utf-8", check=False,
            )
            self.assertEqual(result.returncode, EXIT_FAILURE)
            self.assertIn("должны отличаться", result.stderr)
            self.assertEqual(path.read_text(encoding="utf-8"), VALID_SOURCE)

    def test_output_io_error(self) -> None:
        """Ошибка записи возвращает ненулевой код без traceback."""
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "program.json"
            source.write_text(VALID_SOURCE, encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-X", "utf8", "-m", "src.uvm",
                 "--input", str(source), "--output", directory],
                cwd=PROJECT_DIRECTORY, capture_output=True, text=True,
                encoding="utf-8", check=False,
            )
            self.assertEqual(result.returncode, EXIT_FAILURE)
            self.assertEqual(result.stdout, "")
            self.assertNotIn("Traceback", result.stderr)
