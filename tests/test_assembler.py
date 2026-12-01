"""Тесты команд варианта 25, границ полей и ошибок входной программы."""

import json
import tempfile
import unittest
from pathlib import Path

from uvm.assembler import assemble, assemble_file
from uvm.errors import AssemblerError
from uvm.listing import format_program
from uvm.models import Instruction

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class AssemblerTests(unittest.TestCase):
    """Проверки промежуточного представления и формата JSON-программы."""

    def test_load_constant_from_specification(self) -> None:
        """Загрузка константы дает A=0, B=3, C=358 из задания."""
        program = assemble('[{"command": "load_const", "B": 3, "C": 358}]')
        self.assertEqual(program[0].as_fields(), {"A": 0, "B": 3, "C": 358})

    def test_read_memory_from_specification(self) -> None:
        """Чтение памяти дает A=6, B=99, C=26 из задания."""
        program = assemble('[{"command": "read_mem", "B": 99, "C": 26}]')
        self.assertEqual(program[0].as_fields(), {"A": 6, "B": 99, "C": 26})

    def test_write_memory_from_specification(self) -> None:
        """Запись памяти дает A=3, B=14, C=28 из задания."""
        program = assemble('[{"command": "write_mem", "B": 14, "C": 28}]')
        self.assertEqual(program[0].as_fields(), {"A": 3, "B": 14, "C": 28})

    def test_modulo_from_specification(self) -> None:
        """Остаток дает все четыре поля из теста спецификации."""
        program = assemble(
            '[{"command": "mod", "B": 46, "C": 74, "D": 846}]'
        )
        self.assertEqual(
            program[0].as_fields(), {"A": 1, "B": 46, "C": 74, "D": 846}
        )

    def test_program_matches_specification_listing(self) -> None:
        """Поля и порядок всех четырех команд совпадают с эталоном."""
        program = assemble_file(EXAMPLES / "spec_tests.json")
        expected = (EXAMPLES / "spec_tests.expected.txt").read_text(
            encoding="utf-8"
        )
        self.assertEqual(format_program(program) + "\n", expected)

    def test_internal_representation(self) -> None:
        """Транслятор возвращает список объектов с числовыми полями."""
        program = assemble('[{"command": "load_const", "B": 3, "C": 358}]')
        self.assertEqual(program, [Instruction("load_const", 0, 3, 358)])

    def test_empty_program(self) -> None:
        """Пустой массив задает программу без команд."""
        self.assertEqual(assemble("[]"), [])
        self.assertEqual(format_program([]), "")

    def test_boundary_values(self) -> None:
        """Допускаются нули и максимумы беззнаковых полей."""
        program = assemble_file(EXAMPLES / "limits.json")
        expected = [
            {"A": 0, "B": 0, "C": 0},
            {"A": 0, "B": 127, "C": 32767},
            {"A": 6, "B": 127, "C": 0},
            {"A": 3, "B": 0, "C": 127},
            {"A": 1, "B": 127, "C": 127, "D": 2047},
        ]
        self.assertEqual([item.as_fields() for item in program], expected)

    def test_out_of_range_fields(self) -> None:
        """Каждый тип поля проверяется на выход за обе границы."""
        cases = [
            ("load_const", "B", -1), ("load_const", "B", 128),
            ("load_const", "C", -1), ("load_const", "C", 32768),
            ("read_mem", "B", 128), ("read_mem", "C", 128),
            ("write_mem", "B", 128), ("write_mem", "C", -1),
            ("write_mem", "C", 128), ("mod", "C", 128),
            ("mod", "D", -1), ("mod", "D", 2048),
        ]
        for command, field, value in cases:
            item = {"command": command, "B": 0, "C": 0}
            if command == "mod":
                item["D"] = 0
            item[field] = value
            with self.subTest(command=command, field=field, value=value):
                with self.assertRaisesRegex(AssemblerError, "диапазоне"):
                    assemble(json.dumps([item]))

    def test_non_integer_operands(self) -> None:
        """Строки, дроби, null, объекты и bool не являются целыми полями."""
        for value in [True, False, None, "3", 3.0, {}, []]:
            item = {"command": "load_const", "B": value, "C": 0}
            with self.subTest(value=value):
                with self.assertRaisesRegex(AssemblerError, "целым числом"):
                    assemble(json.dumps([item]))

    def test_unknown_commands(self) -> None:
        """Неподдерживаемые мнемоники и неверный тип имени отклоняются."""
        for command in ["unknown", "LOAD_CONST", "", None, 0, [], {}]:
            with self.subTest(command=command):
                with self.assertRaisesRegex(AssemblerError, "неизвестная"):
                    assemble(json.dumps([{"command": command}]))

    def test_missing_fields(self) -> None:
        """Каждое обязательное поле должно присутствовать в команде."""
        source = {"command": "mod", "B": 1, "C": 2, "D": 3}
        for field in ["command", "B", "C", "D"]:
            item = {key: value for key, value in source.items() if key != field}
            with self.subTest(field=field):
                with self.assertRaises(AssemblerError):
                    assemble(json.dumps([item]))

    def test_extra_fields(self) -> None:
        """Поле A выводится автоматически; неизвестные поля запрещены."""
        for extra in ["A", "D", "b", "description"]:
            item = {"command": "load_const", "B": 0, "C": 0, extra: 0}
            with self.subTest(extra=extra):
                with self.assertRaisesRegex(AssemblerError, "лишние поля"):
                    assemble(json.dumps([item]))

    def test_wrong_document_shape(self) -> None:
        """Программа является массивом, а каждая команда — объектом."""
        for source in ["{}", "null", "1", '"text"', "[1]", "[[]]", "[null]"]:
            with self.subTest(source=source):
                with self.assertRaises(AssemblerError):
                    assemble(source)

    def test_malformed_json(self) -> None:
        """Синтаксические ошибки JSON содержат строку и столбец."""
        for source in ["", "[", "[{]", "[{},]", "[] []", "// comment\n[]"]:
            with self.subTest(source=source):
                with self.assertRaisesRegex(AssemblerError, "строка"):
                    assemble(source)

    def test_duplicate_keys(self) -> None:
        """Повторное поле не приводит к молчаливой потере первого значения."""
        source = '[{"command":"load_const", "B":1, "B":2, "C":3}]'
        with self.assertRaisesRegex(AssemblerError, "Повторный ключ"):
            assemble(source)

    def test_non_standard_json_numbers(self) -> None:
        """NaN и Infinity не входят в язык ассемблера JSON."""
        for token in ["NaN", "Infinity", "-Infinity"]:
            with self.subTest(token=token):
                with self.assertRaisesRegex(AssemblerError, "константа JSON"):
                    assemble(f'[{token}]')

    def test_error_identifies_instruction(self) -> None:
        """В диагностике указан номер неверной команды, начиная с единицы."""
        source = '[{"command":"load_const", "B":0, "C":1}, {}]'
        with self.assertRaisesRegex(AssemblerError, "Команда 2"):
            assemble(source)

    def test_bom_and_windows_newlines(self) -> None:
        """Допускаются BOM и окончания строк CRLF."""
        source = '\ufeff[\r\n{"command":"load_const", "B":0, "C":1}\r\n]'
        self.assertEqual(
            assemble(source)[0].as_fields(), {"A": 0, "B": 0, "C": 1}
        )

    def test_missing_file(self) -> None:
        """Отсутствующий исходный файл дает ошибку ассемблера."""
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(AssemblerError, "Не удалось прочитать"):
                assemble_file(Path(directory) / "missing.json")

    def test_invalid_utf8_file(self) -> None:
        """Неверная кодировка входного файла диагностируется."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.json"
            path.write_bytes(b"\xff\xfe")
            with self.assertRaises(AssemblerError):
                assemble_file(path)
