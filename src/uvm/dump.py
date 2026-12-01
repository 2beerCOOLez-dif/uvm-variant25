"""Сохранение включительного диапазона общей памяти в формате JSON."""

import json
from pathlib import Path

from .memory import Memory

JSON_INDENT = 4


def write_dump(path: Path, memory: Memory, start: int, end: int) -> None:
    """Сохранить границы диапазона и значения его ячеек в UTF-8."""
    document = {
        "start": start, "end": end, "memory": memory.snapshot(start, end),
    }
    text = json.dumps(document, ensure_ascii=False, indent=JSON_INDENT)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text + "\n", encoding="utf-8")
