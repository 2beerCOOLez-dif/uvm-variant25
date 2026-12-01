"""CLI ассемблера: JSON-программа, бинарный результат и тестовый листинг."""

import argparse
import sys
from pathlib import Path

from .assembler import assemble_file
from .errors import AssemblerError
from .machine_code import encode_program, format_machine_code
from .output import write_binary

EXIT_SUCCESS = 0
EXIT_FAILURE = 1


def create_parser() -> argparse.ArgumentParser:
    """Описать исходный файл, бинарный результат и режим вывода байтов."""
    parser = argparse.ArgumentParser(
        description="Ассемблер УВМ, вариант 25. Этап 2: машинный код."
    )
    parser.add_argument(
        "--input", "-i", type=Path, required=True,
        help="Исходная JSON-программа",
    )
    parser.add_argument(
        "--output", "-o", type=Path, required=True,
        help="Путь к бинарному результату; папка создается автоматически",
    )
    parser.add_argument(
        "--test", action="store_true", help="Вывести байты каждой команды"
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Выполнить трансляцию и вернуть ненулевой код при ошибке программы."""
    args = create_parser().parse_args(argv)
    try:
        program = assemble_file(args.input)
        code = encode_program(program)
        write_binary(args.input, args.output, code)
    except (AssemblerError, OSError, RecursionError) as error:
        print(f"Ошибка ассемблера: {error}", file=sys.stderr)
        return EXIT_FAILURE
    print(f"Ассемблировано команд: {len(program)}")
    if args.test:
        listing = format_machine_code(code)
        if listing:
            print(listing)
    return EXIT_SUCCESS
