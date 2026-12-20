"""Compare the parsers against the original recursive algorithms on random trees.

Read the TESTING.md document for more information.
"""

import random
from typing import Any

import pytest

from meta_json import MetaJson
from meta_json.layer_parser import LayersParser
from tests import reference

SEEDS = range(20)
TREES_PER_SEED = 300
SCALARS = [0, 1, -7, 2.5, float("nan"), True, False, None, "", "text", "1970",
           "2020-01-31", "12/31/1999", "Dec 19, 2014", "2023-02-31"]  # fmt: skip


def random_json(rng: random.Random, depth: int) -> Any:
    """Random JSON value: nested dicts and lists, empty containers, repeated keys."""
    roll = rng.random()
    if depth == 0 or roll < 0.3:
        return rng.choice(SCALARS)
    if roll < 0.65:
        size = rng.randint(0, 4)
        return {
            f"k{rng.randint(0, 5)}": random_json(rng, depth - 1) for _ in range(size)
        }
    return [random_json(rng, depth - 1) for _ in range(rng.randint(0, 4))]


def count_nodes(value: Any) -> int:
    if isinstance(value, dict):
        return 1 + sum(count_nodes(v) for v in value.values())
    if isinstance(value, list):
        return 1 + sum(count_nodes(v) for v in value)
    return 1


def trees(seed: int) -> list[Any]:
    rng = random.Random(seed)
    return [random_json(rng, rng.randint(0, 7)) for _ in range(TREES_PER_SEED)]


@pytest.mark.parametrize("seed", SEEDS)
def test_types_match_reference(seed: int):
    for tree in trees(seed):
        assert MetaJson(tree).types() == reference.types(tree), tree


@pytest.mark.parametrize("seed", SEEDS)
def test_attributes_match_reference(seed: int):
    for tree in trees(seed):
        assert MetaJson(tree).attributes() == reference.attributes(tree), tree


@pytest.mark.parametrize("seed", SEEDS)
def test_layers_match_reference(seed: int):
    for tree in trees(seed):
        assert MetaJson(tree).layers() == reference.layers(tree), tree


@pytest.mark.parametrize("seed", SEEDS)
def test_legacy_layer_methods_match_layers(seed: int):
    """layer_parser/layer_processing/layers_retrieval are still public API."""
    lp = LayersParser()
    for tree in trees(seed):
        legacy = lp.layers_retrieval(lp.layer_processing(lp.layer_parser(tree)))
        assert legacy == lp.layers(tree), tree


@pytest.mark.parametrize("seed", SEEDS)
def test_stats_account_for_every_value(seed: int):
    """Every value below the root is counted exactly once, as null or not."""
    for tree in trees(seed):
        stats = MetaJson(tree).stats()
        counted = sum(s.count + s.nulls for s in stats.values())
        assert counted == count_nodes(tree) - 1, tree


def test_shared_references_are_not_cycles():
    shared = {"a": [1, {"b": None}]}
    tree = {"x": shared, "y": [shared, shared]}
    meta = MetaJson(tree)
    assert meta.types() == reference.types(tree)
    assert meta.attributes() == reference.attributes(tree)
    assert meta.layers() == reference.layers(tree)
    assert meta.stats()["y[].a[].b"].nulls == 2
