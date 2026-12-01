"""Строгое чтение JSON без повторных ключей и нестандартных чисел."""

import json

from .errors import AssemblerError


def unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    """Собрать объект JSON, сообщив об ошибке при повторном ключе."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise AssemblerError(f"Повторный ключ JSON: {key!r}")
        result[key] = value
    return result


def reject_constant(token: str) -> None:
    """Запретить NaN и Infinity, отсутствующие в стандартном JSON."""
    raise AssemblerError(f"Недопустимая константа JSON: {token}")


def read_json(source: str) -> list[object]:
    """Прочитать список команд или выдать понятную диагностику."""
    try:
        result = json.loads(
            source.removeprefix("\ufeff"), object_pairs_hook=unique_object,
            parse_constant=reject_constant,
        )
    except json.JSONDecodeError as error:
        raise AssemblerError(
            f"Ошибка JSON: строка {error.lineno}, столбец {error.colno}: "
            f"{error.msg}"
        ) from error
    except ValueError as error:
        raise AssemblerError(f"Ошибка значения JSON: {error}") from error
    if not isinstance(result, list):
        raise AssemblerError("Программа должна быть массивом JSON")
    return result
