"""MetaJson.stats(). Read the TESTING.md document for more information."""

import json
from typing import Any

from meta_json import AttributeStats, MetaJson, Stats

README_EXAMPLE = {
    "name": "John Doe",
    "contact": "john_doe[at]mailnet",
    "status": {
        "start_date": "1970-01-01",
        "active": "true",
        "credits": {"due": 10, "remaining": 90},
    },
}

RECORDS = {
    "users": [
        {"id": 1, "score": 9.5, "tags": ["a", "b"], "joined": "2021-03-04T10:00:00Z"},
        {"id": 2, "score": 7, "tags": [], "joined": "04/03/2021"},
        {"id": 3, "score": None, "tags": ["a"], "joined": "n/a"},
    ]
}


def test_display_like_pandas():
    assert repr(MetaJson(README_EXAMPLE).stats()) == "\n".join(
        [
            "                             dtype  count  nulls  unique  min  max",
            "name                           str      1      0       1",
            "contact                        str      1      0       1",
            "status                        dict      1      0",
            "status.start_date         datetime      1      0       1",
            "status.active                  str      1      0       1",
            "status.credits                dict      1      0",
            "status.credits.due             int      1      0       1   10   10",
            "status.credits.remaining       int      1      0       1   90   90",
        ]
    )


def test_list_items_are_aggregated():
    stats = MetaJson(RECORDS).stats()
    assert list(stats) == [
        "users",
        "users[]",
        "users[].id",
        "users[].score",
        "users[].tags",
        "users[].tags[]",
        "users[].joined",
    ]
    assert stats["users"] == AttributeStats("list", 1, 0, None, None, None)
    assert stats["users[]"] == AttributeStats("dict", 3, 0, None, None, None)
    assert stats["users[].id"] == AttributeStats("int", 3, 0, 3, 1, 3)
    assert stats["users[].score"] == AttributeStats("float|int", 2, 1, 2, 7, 9.5)
    assert stats["users[].tags[]"] == AttributeStats("str", 3, 0, 2, None, None)
    # Most frequent type first.
    assert stats["users[].joined"].dtype == "datetime|str"


def test_display_rounds_floats_only():
    stats = MetaJson({"v": [0.123456789, 123456789, 2.5]}).stats()
    assert repr(stats).splitlines()[2].split()[-2:] == ["0.123457", "123456789"]
    assert stats["v[]"].min == 0.123456789  # Exact values are kept.


def test_nulls_only():
    stats = MetaJson({"a": None, "b": [None, None]}).stats()
    assert stats["a"] == AttributeStats("NoneType", 0, 1, None, None, None)
    assert stats["b[]"] == AttributeStats("NoneType", 0, 2, None, None, None)


def test_unique_distinguishes_types():
    stats = MetaJson({"v": [1, 1.0, True, "1", 1]}).stats()
    assert stats["v[]"].unique == 4


def test_min_max_skip_bool_and_nan():
    stats = MetaJson({"v": [True, 3, float("nan"), -2.5, False]}).stats()
    assert (stats["v[]"].min, stats["v[]"].max) == (-2.5, 3)
    assert MetaJson({"v": [True, False]}).stats()["v[]"].min is None


def test_root_list_and_nested_lists():
    stats = MetaJson([{"a": 1}, [2, "x"]]).stats()
    assert list(stats) == ["[]", "[].a", "[][]"]
    assert stats["[]"].dtype == "dict|list"
    assert stats["[][]"].dtype == "int|str"


def test_non_string_keys():
    assert list(MetaJson({1: {2: "x"}}).stats()) == ["1", "1.2"]


def test_empty_and_scalar_roots():
    responses: list[Any] = [{}, [], "text", 1, None]
    for response in responses:
        stats = MetaJson(response).stats()
        assert isinstance(stats, Stats)
        assert len(stats) == 0
        assert repr(stats) == "Stats: no attributes"


def test_to_dict_is_json_serializable():
    as_dict = MetaJson(RECORDS).stats().to_dict()
    assert as_dict["users[].id"] == {
        "dtype": "int",
        "count": 3,
        "nulls": 0,
        "unique": 3,
        "min": 1,
        "max": 3,
    }
    assert json.loads(json.dumps(as_dict)) == as_dict
