import math
from collections.abc import Iterator, Mapping
from dataclasses import asdict, dataclass
from typing import Any

from meta_json.type_parser import type_name

_COLUMNS = ("dtype", "count", "nulls", "unique", "min", "max")


@dataclass(frozen=True)
class AttributeStats:
    """Statistics of every value found under one attribute path.

    Attributes
    ----------
    dtype: str
        Type names of the non-null values, most frequent first and joined
        by "|" when mixed (e.g. "int|str"). "NoneType" if only nulls.
    count: int
        Number of non-null values.
    nulls: int
        Number of null (None) values.
    unique: int or None
        Number of distinct non-null scalar values; None for paths that only
        hold dicts or lists.
    min, max: int, float or None
        Smallest and largest numeric value (bool excluded); None if the path
        holds no numbers.
    """

    dtype: str
    count: int
    nulls: int
    unique: int | None
    min: int | float | None
    max: int | float | None


class Stats(Mapping[str, AttributeStats]):
    """Statistics per attribute path, displayed as a pandas-like table.

    Paths join nested keys with "." and mark list items with "[]", so values
    from every item of a list are aggregated under the same path
    (e.g. "items[].name").
    """

    def __init__(self, attributes: dict[str, AttributeStats]) -> None:
        self._attributes = attributes

    def __getitem__(self, path: str) -> AttributeStats:
        return self._attributes[path]

    def __iter__(self) -> Iterator[str]:
        return iter(self._attributes)

    def __len__(self) -> int:
        return len(self._attributes)

    def to_dict(self) -> dict[str, dict[str, Any]]:
        """Return the statistics as plain dictionaries (JSON serializable).

        Also useful to build a DataFrame:
        ``pandas.DataFrame.from_dict(stats.to_dict(), orient="index")``.
        """
        return {path: asdict(s) for path, s in self._attributes.items()}

    def __repr__(self) -> str:
        if not self._attributes:
            return "Stats: no attributes"
        rows = [
            [path, *(_display(v) for v in asdict(s).values())]
            for path, s in self._attributes.items()
        ]
        header = ["", *_COLUMNS]
        widths = [max(len(r[i]) for r in [header, *rows]) for i in range(len(header))]
        # Like pandas: index left-aligned, columns right-aligned.
        return "\n".join(
            "  ".join(
                [r[0].ljust(widths[0])]
                + [cell.rjust(w) for cell, w in zip(r[1:], widths[1:])]
            ).rstrip()
            for r in [header, *rows]
        )


def _display(value: Any) -> str:
    """Table cell: empty for None and, like pandas, 6 significant digits."""
    if value is None:
        return ""
    if isinstance(value, float):
        return f"{value:.6g}"
    return str(value)


class _Accumulator:
    """Running statistics for a single attribute path."""

    __slots__ = ("types", "nulls", "values", "low", "high")

    def __init__(self) -> None:
        self.types: dict[str, int] = {}
        self.nulls = 0
        self.values: set[tuple[type, Any]] | None = None
        self.low: int | float | None = None
        self.high: int | float | None = None

    def add_scalar(self, value: Any) -> None:
        if value is None:
            self.nulls += 1
            return
        name = type_name(value)
        self.types[name] = self.types.get(name, 0) + 1
        if self.values is None:
            self.values = set()
        try:  # The type is part of the key so that 1, 1.0 and True differ.
            self.values.add((type(value), value))
        except TypeError:  # Unhashable non-JSON value: not counted as unique.
            pass
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            if isinstance(value, float) and math.isnan(value):
                return
            if self.low is None or value < self.low:
                self.low = value
            if self.high is None or value > self.high:
                self.high = value

    def add_container(self, name: str) -> None:
        self.types[name] = self.types.get(name, 0) + 1

    def result(self) -> AttributeStats:
        # sorted() is stable: ties keep the order in which types were seen.
        ranked = sorted(self.types, key=self.types.__getitem__, reverse=True)
        return AttributeStats(
            dtype="|".join(ranked) if ranked else "NoneType",
            count=sum(self.types.values()),
            nulls=self.nulls,
            unique=None if self.values is None else len(self.values),
            min=self.low,
            max=self.high,
        )


class StatsParser:
    """Stats parser class."""

    @staticmethod
    def stats_parser(response: Any) -> Stats:
        """Given a JSON response, compute statistics per attribute path.

        Attributes
        ----------
        response:
            Deserialized JSON response, could be total or partial.

        Returns
        -------
        Stats
            Mapping of attribute path to AttributeStats, in order of first
            appearance, that prints as a table.

        Raises
        ------
        ValueError
            If the response contains a circular reference.
        """
        accumulators: dict[str, _Accumulator] = {}
        if not isinstance(response, (dict, list)):
            return Stats({})
        # Each frame: (children, path prefix for dict keys or None for list
        # items, path of list items, container id). Iterative, so deep JSON
        # can't hit the recursion limit.
        stack: list[tuple[Iterator[Any], str | None, str, int]] = []
        on_path: set[int] = set()

        def enter(container: Any, path: str) -> None:
            if id(container) in on_path:
                raise ValueError("Circular reference detected")
            on_path.add(id(container))
            if isinstance(container, dict):
                prefix = f"{path}." if path else ""
                stack.append((iter(container.items()), prefix, "", id(container)))
            else:
                stack.append((iter(container), None, f"{path}[]", id(container)))

        enter(response, "")
        while stack:
            children, prefix, item_path, _ = stack[-1]
            for child in children:
                if prefix is None:
                    path, value = item_path, child
                else:
                    path, value = f"{prefix}{child[0]}", child[1]
                acc = accumulators.get(path)
                if acc is None:
                    acc = accumulators[path] = _Accumulator()
                if isinstance(value, (dict, list)):
                    acc.add_container("dict" if isinstance(value, dict) else "list")
                    enter(value, path)
                    break  # Descend first; this level resumes afterwards.
                acc.add_scalar(value)
            else:
                on_path.discard(stack.pop()[3])
        return Stats({path: acc.result() for path, acc in accumulators.items()})
