"""Deeply nested JSON (far beyond the recursion limit) and circular references.

Structures are built and checked with loops: comparing or printing them with
== or repr would itself hit the recursion limit.

Read the TESTING.md document for more information.
"""

import sys
from typing import Any

import pytest

from meta_json import MetaJson

DEPTH = max(20_000, 10 * sys.getrecursionlimit())
# Path strings grow with depth, so stats output is quadratic in depth.
STATS_DEPTH = 3 * sys.getrecursionlimit()


def dict_chain(depth: int) -> dict[str, Any]:
    """{"k": {"k": ... {"k": 1}}} with `depth` dicts."""
    root: dict[str, Any] = {}
    node = root
    for _ in range(depth - 1):
        node["k"] = node = {}
    node["k"] = 1
    return root


def list_chain(depth: int) -> list[Any]:
    """[[[...[1]...]]] with `depth` lists."""
    root: list[Any] = []
    node = root
    for _ in range(depth - 1):
        child: list[Any] = []
        node.append(child)
        node = child
    node.append(1)
    return root


def mixed_chain(depth: int) -> dict[str, Any]:
    """{"k": [{"k": [ ... {"k": 1} ]}]} with `depth` dicts."""
    root: dict[str, Any] = {}
    node = root
    for _ in range(depth - 1):
        child: dict[str, Any] = {}
        node["k"] = [child]
        node = child
    node["k"] = 1
    return root


def test_types_dict_chain():
    node = MetaJson(dict_chain(DEPTH)).types()
    for _ in range(DEPTH - 1):
        assert list(node) == ["k"]
        node = node["k"]
    assert node == {"k": "int"}


def test_types_list_chain():
    node = MetaJson(list_chain(DEPTH)).types()
    for _ in range(DEPTH - 1):
        assert isinstance(node, list) and len(node) == 1
        node = node[0]
    assert node == ["int"]


def test_attributes_dict_chain():
    assert MetaJson(dict_chain(DEPTH)).attributes() == [["k"], ["k"] * (DEPTH - 1)]


def test_attributes_list_chain():
    assert MetaJson(list_chain(DEPTH)).attributes() == []


def test_attributes_mixed_chain():
    assert MetaJson(mixed_chain(DEPTH)).attributes() == [["k"], ["k"] * (DEPTH - 1)]


def test_layers_dict_chain():
    layers = MetaJson(dict_chain(DEPTH)).layers()
    assert layers == {f"layer_{i}": ["k"] for i in range(DEPTH)}


def test_layers_list_chain():
    assert MetaJson(list_chain(DEPTH)).layers() == {}


def test_layers_mixed_chain():
    layers = MetaJson(mixed_chain(DEPTH)).layers()
    assert layers == {f"layer_{i}": ["k"] for i in range(DEPTH)}


def test_stats_dict_chain():
    stats = MetaJson(dict_chain(STATS_DEPTH)).stats()
    assert len(stats) == STATS_DEPTH
    deepest = ".".join(["k"] * STATS_DEPTH)
    assert stats[deepest].dtype == "int"
    assert all(s.dtype == "dict" for path, s in stats.items() if path != deepest)


def test_stats_mixed_chain():
    stats = MetaJson(mixed_chain(STATS_DEPTH)).stats()
    assert len(stats) == 2 * STATS_DEPTH - 1  # "k" and "k[]" per level.
    assert stats[".".join(["k[]"] * (STATS_DEPTH - 1) + ["k"])].dtype == "int"


def self_referencing_dict() -> dict[str, Any]:
    tree: dict[str, Any] = {"a": 1}
    tree["self"] = tree
    return tree


def self_referencing_list() -> list[Any]:
    tree: list[Any] = [1]
    tree.append(tree)
    return tree


def indirect_cycle() -> dict[str, Any]:
    inner: dict[str, Any] = {"b": []}
    tree = {"a": [{"c": inner}]}
    inner["b"].append(tree)
    return tree


@pytest.mark.parametrize(
    "build", [self_referencing_dict, self_referencing_list, indirect_cycle]
)
@pytest.mark.parametrize("method", ["types", "attributes", "layers", "stats"])
def test_circular_references_raise(build: Any, method: str):
    with pytest.raises(ValueError, match="Circular reference"):
        getattr(MetaJson(build()), method)()
