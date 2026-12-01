"""Запись машинного кода в бинарный файл результата."""

from pathlib import Path

from .errors import AssemblerError


def check_distinct_paths(input_path: Path, output_path: Path) -> None:
    """Запретить перезапись исходника, включая ссылки на тот же файл."""
    if input_path.resolve() == output_path.resolve():
        raise AssemblerError("Исходный и выходной файлы должны отличаться")
    if output_path.exists() and input_path.samefile(output_path):
        raise AssemblerError("Исходный и выходной файлы должны отличаться")


def write_binary(input_path: Path, output_path: Path, code: bytes) -> None:
    """Создать папку результата и записать байты после проверки путей."""
    check_distinct_paths(input_path, output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(code)
