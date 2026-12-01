"""Аргументы ассемблера и вывод промежуточного представления этапа 1."""

import argparse
import sys
from pathlib import Path

from .assembler import assemble_file
from .errors import AssemblerError
from .listing import format_program

EXIT_SUCCESS = 0
EXIT_FAILURE = 1


def create_parser() -> argparse.ArgumentParser:
    """Описать исходный файл, будущий бинарный результат и режим тестов."""
    parser = argparse.ArgumentParser(
        description="Ассемблер УВМ, вариант 25. Этап 1: разбор JSON."
    )
    parser.add_argument(
        "--input", "-i", type=Path, required=True,
        help="Исходная JSON-программа",
    )
    parser.add_argument(
        "--output", "-o", type=Path, required=True,
        help="Путь к бинарному результату; запись реализуется на этапе 2",
    )
    parser.add_argument(
        "--test", action="store_true", help="Вывести поля A, B, C, D команд"
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Выполнить трансляцию и вернуть ненулевой код при ошибке программы."""
    args = create_parser().parse_args(argv)
    try:
        program = assemble_file(args.input)
    except (AssemblerError, RecursionError) as error:
        print(f"Ошибка ассемблера: {error}", file=sys.stderr)
        return EXIT_FAILURE
    if args.test:
        listing = format_program(program)
        if listing:
            print(listing)
    else:
        print("Программа переведена в промежуточное представление.")
    return EXIT_SUCCESS
