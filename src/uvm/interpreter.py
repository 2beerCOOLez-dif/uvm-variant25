"""CLI интерпретатора: бинарная программа, путь к JSON-дампу и диапазон."""

import argparse
import sys
from pathlib import Path

from .dump import write_dump
from .errors import AssemblerError, MachineError
from .memory import check_range
from .output import check_distinct_paths
from .virtual_machine import VirtualMachine

EXIT_SUCCESS = 0
EXIT_FAILURE = 1


def create_parser() -> argparse.ArgumentParser:
    """Описать параметры бинарного входа, JSON-выхода и границ дампа."""
    parser = argparse.ArgumentParser(
        description="Интерпретатор УВМ, вариант 25. Этап 4: взятие остатка."
    )
    parser.add_argument(
        "--input", "-i", type=Path, required=True, help="Бинарная программа"
    )
    parser.add_argument(
        "--output", "-o", type=Path, required=True, help="JSON-дамп памяти"
    )
    parser.add_argument(
        "--start", type=int, required=True,
        help="Первый адрес дампа включительно",
    )
    parser.add_argument(
        "--end", type=int, required=True, help="Последний адрес включительно"
    )
    return parser


def run_program(
    input_path: Path, output_path: Path, start: int, end: int,
) -> int:
    """Выполнить файл и сохранить дамп только после успешного завершения."""
    check_range(start, end)
    check_distinct_paths(input_path, output_path)
    machine = VirtualMachine(input_path.read_bytes())
    count = machine.run()
    write_dump(output_path, machine.memory, start, end)
    return count


def main(argv: list[str] | None = None) -> int:
    """Запустить интерпретатор и диагностировать ошибки без traceback."""
    args = create_parser().parse_args(argv)
    try:
        count = run_program(args.input, args.output, args.start, args.end)
    except (MachineError, AssemblerError, OSError) as error:
        print(f"Ошибка интерпретатора: {error}", file=sys.stderr)
        return EXIT_FAILURE
    print(f"Выполнено команд: {count}")
    print(f"Дамп памяти сохранен: {args.output}")
    return EXIT_SUCCESS


if __name__ == "__main__":
    raise SystemExit(main())
