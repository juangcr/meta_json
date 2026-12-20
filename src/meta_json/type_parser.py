import re
from datetime import date, datetime
from functools import lru_cache
from typing import Any

from dateutil import parser as date_parser

# A standalone 4-digit run (a plausible year) that is not part of a longer number.
_YEAR = re.compile(r"(?<!\d)\d{4}(?!\d)")
# Longer strings are treated as free text rather than as a single date.
_MAX_DATETIME_LENGTH = 64
# Two sets of defaults: if a parsed component changes with the default,
# it was not present in the string.
_DEFAULT_A = datetime(1, 1, 1)
_DEFAULT_B = datetime(2, 2, 2)
_TYPE_NAMES: dict[type, str] = {}
# Fast path for the most common API format (ISO 8601 with "-" separators).
_ISO_8601 = re.compile(
    r"(\d{4})-(\d{2})-(\d{2})"
    r"(?:[T ](\d{2}):(\d{2})(?::(\d{2})(?:\.\d{1,6})?)?"
    r"(?:Z|[+-](?:[01]\d|2[0-3])(?::?[0-5]\d)?)?)?"  # Zone only after a time.
)


def is_datetime(value: str) -> bool:
    """Determine if a string holds a complete date (year, month and day).

    Parsing is delegated to ``dateutil``, so ISO 8601, RFC 2822, numeric dates
    with ``-``, ``/`` or ``.`` separators (day- or month-first) and dates with
    month names are recognized, with or without a time and time zone. To avoid
    false positives, the string must contain a 4-digit year, must not be made
    of digits only (e.g. ids) and must specify year, month and day explicitly.

    Attributes
    ----------
    value: str
        Variable to evaluate.

    Returns
    -------
    bool
        True if a datetime, false otherwise.
    """
    if (
        len(value) > _MAX_DATETIME_LENGTH
        or value.isdigit()
        or _YEAR.search(value) is None
    ):
        return False
    iso = _ISO_8601.fullmatch(value)
    if iso is not None:
        year, month, day, hour, minute, second = iso.groups()
        try:  # Same result as dateutil, without its cost: validate the values.
            datetime(
                int(year),
                int(month),
                int(day),
                int(hour or 0),
                int(minute or 0),
                int(second or 0),
            )
        except ValueError:
            return False
        return True
    return _parse_datetime(value)


@lru_cache(maxsize=4096)
def _parse_datetime(value: str) -> bool:
    """Full dateutil parse, requiring explicit year, month and day."""
    try:
        # ignoretz: time zones are irrelevant here and unknown ones would warn.
        first = date_parser.parse(value, default=_DEFAULT_A, ignoretz=True)
        if first.year != 1 and first.month != 1 and first.day != 1:
            return True  # No component can have come from the defaults.
        second = date_parser.parse(value, default=_DEFAULT_B, ignoretz=True)
    except (ValueError, OverflowError):
        return False
    return (first.year, first.month, first.day) == (
        second.year,
        second.month,
        second.day,
    )


def type_name(value: Any) -> str:
    """Return the type name of a non-container value.

    Attributes
    ----------
    value:
        Scalar value from a deserialized JSON.

    Returns
    -------
    str
        "datetime" for dates, otherwise the type name (e.g. "str", "int").
    """
    if isinstance(value, str):
        return "datetime" if is_datetime(value) else "str"
    if isinstance(value, date):  # Also covers datetime.datetime.
        return "datetime"
    value_type = type(value)
    name = _TYPE_NAMES.get(value_type)
    if name is None:
        name = _TYPE_NAMES[value_type] = re.sub("(<class '|'>)", "", str(value_type))
    return name


class TypesParser:
    """types parser class"""

    def type_parser(self, response: Any) -> Any:
        """Given a JSON response, create a dictionary with the value types
        instead of the actual values.

        Attributes
        ----------
        response:
            Deserialized JSON response, could be total or partial.

        Return
        -------
        list, dict, str
            Same response but with data types instead of values.

        Raises
        ------
        ValueError
            If the response contains a circular reference.
        """
        if not isinstance(response, (dict, list)):
            return type_name(response)
        root: Any = {} if isinstance(response, dict) else []
        # Iterative depth-first walk, so deep JSON can't hit the recursion
        # limit. Integers on the stack mark when a container's subtree is
        # done, so `on_path` only ever holds the current chain of ancestors.
        stack: list[Any] = [(response, root)]
        on_path: set[int] = set()
        while stack:
            item = stack.pop()
            if isinstance(item, int):
                on_path.discard(item)
                continue
            source, target = item
            if id(source) in on_path:
                raise ValueError("Circular reference detected")
            on_path.add(id(source))
            stack.append(id(source))
            if isinstance(source, dict):
                for key, value in source.items():
                    if isinstance(value, dict):
                        target[key] = child = {}
                        stack.append((value, child))
                    elif isinstance(value, list):
                        target[key] = child = []
                        stack.append((value, child))
                    else:
                        target[key] = type_name(value)
            else:
                for value in source:
                    if isinstance(value, dict):
                        child = {}
                        stack.append((value, child))
                    elif isinstance(value, list):
                        child = []
                        stack.append((value, child))
                    else:
                        child = type_name(value)
                    target.append(child)
        return root
