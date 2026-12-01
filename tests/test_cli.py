"""Интеграционные тесты аргументов CLI, потоков и границ первого этапа."""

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
        """В stdout выводятся только поля команды в требуемом формате."""
        result, output = invoke_cli(VALID_SOURCE)
        self.assertEqual(result.returncode, EXIT_SUCCESS, result.stderr)
        self.assertEqual(result.stdout, "A=0, B=3, C=358\n")
        self.assertEqual(result.stderr, "")
        self.assertIsNone(output)

    def test_full_specification(self) -> None:
        """CLI воспроизводит все четыре теста варианта 25."""
        examples = PROJECT_DIRECTORY / "examples"
        result, _ = invoke_cli(
            (examples / "spec_tests.json").read_text(encoding="utf-8")
        )
        expected = (examples / "spec_tests.expected.txt").read_text(
            encoding="utf-8"
        )
        self.assertEqual(result.returncode, EXIT_SUCCESS, result.stderr)
        self.assertEqual(result.stdout, expected)

    def test_normal_mode(self) -> None:
        """Без --test программа подтверждает разбор и не печатает поля."""
        result, output = invoke_cli(VALID_SOURCE, test_mode=False)
        self.assertEqual(result.returncode, EXIT_SUCCESS)
        self.assertIn("промежуточное представление", result.stdout)
        self.assertNotIn("A=", result.stdout)
        self.assertIsNone(output)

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

    def test_stage_one_preserves_existing_output(self) -> None:
        """Первый этап не изменяет файл будущего машинного кода."""
        result, output = invoke_cli(VALID_SOURCE, previous_output=b"original")
        self.assertEqual(result.returncode, EXIT_SUCCESS)
        self.assertEqual(output, b"original")

    def test_missing_input_file(self) -> None:
        """Ошибка чтения файла не сопровождается traceback."""
        result, _ = invoke_cli(None)
        self.assertEqual(result.returncode, EXIT_FAILURE)
        self.assertIn("Не удалось прочитать", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_empty_program(self) -> None:
        """Для пустой программы тестовый листинг также пуст."""
        result, _ = invoke_cli("[]")
        self.assertEqual(result.returncode, EXIT_SUCCESS)
        self.assertEqual(result.stdout, "")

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
