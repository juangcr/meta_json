"""Datetime detection. Read the TESTING.md document for more information."""

import random
import warnings
from datetime import date, datetime, time

import pytest

from meta_json import type_parser
from meta_json.type_parser import is_datetime, type_name

DATETIMES = [
    # ISO 8601 / RFC 3339
    "2014-12-19",
    "2014-12-19T13:50:51",
    "2014-12-19T13:50:51.644000Z",
    "2014-12-19T13:50:51+05:30",
    "2014-12-19 13:50",
    # Numeric, year first or last, day- or month-first, with - / or .
    "2014/12/20 21:17:56",
    "21-12-2014 22:54:00",
    "22/12/2014",
    "12/24/2014",
    "19.12.2014",
    "2014.12.19",
    "1/5/2014",
    "2014-1-5",
    # Month names, RFC 2822, time zone names
    "Dec 19, 2014",
    "19 December 2014",
    "Fri, 19 Dec 2014 13:50:51 +0000",
    "12-23-2014 12:34:56 EST",
]

NOT_DATETIMES = [
    # Incomplete dates
    "1970",
    "2014",
    "December 2014",
    "Jan 2014",
    "4 May",
    "may",
    "Sat",
    # Invalid dates
    "2023-02-31",
    "2014-00-10",
    "2014-12-19T25:00",
    "0000-00-00",
    "2000-06-03Z",
    # Trailing garbage (the former regex only checked the beginning)
    "2014-12-19abc",
    # Numbers, ids, versions and text
    "20141219",
    "10",
    "1.73",
    "1.2.3",
    "v2.0",
    "user_123",
    "1600 Amphitheatre Parkway",
    "+1 650 253 0000",
    "https://api.dev/api/1/",
    "",
    "blond",
    "Meeting on 19 December 2014 about the quarterly report and the budget",
]


@pytest.mark.parametrize("value", DATETIMES)
def test_datetimes_detected(value: str):
    assert is_datetime(value)


@pytest.mark.parametrize("value", NOT_DATETIMES)
def test_non_datetimes_rejected(value: str):
    assert not is_datetime(value)


def test_no_warnings():
    """Unknown time zones (e.g. EST) must not emit dateutil warnings."""
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        for value in DATETIMES + NOT_DATETIMES:
            is_datetime(value)


def test_type_name():
    assert type_name("2014-12-19") == "datetime"
    assert type_name("1970") == "str"
    assert type_name(1970) == "int"
    assert type_name(1.5) == "float"
    assert type_name(True) == "bool"
    assert type_name(None) == "NoneType"
    # Already deserialized values (not produced by json, but accepted).
    assert type_name(date(2014, 12, 19)) == "datetime"
    assert type_name(datetime(2014, 12, 19, 13, 50)) == "datetime"
    assert type_name(time(13, 50)) == "datetime.time"


def random_iso(rng: random.Random) -> str:
    """ISO-8601-shaped strings, including invalid dates, times and zones."""
    year = rng.choice([rng.randint(0, 9999), 2000, 1900, 2024])
    value = f"{year:04d}-{rng.randint(0, 13):02d}-{rng.randint(0, 32):02d}"
    if rng.random() < 0.7:
        value += rng.choice("T ") + f"{rng.randint(0, 25):02d}:{rng.randint(0, 61):02d}"
        if rng.random() < 0.7:
            value += f":{rng.randint(0, 61):02d}"
            if rng.random() < 0.5:
                value += "." + str(rng.randint(0, 999999)).zfill(rng.randint(1, 6))
        if rng.random() < 0.5:
            value += rng.choice(["Z", "+05:30", "-0800", "+09"])
    return value


def test_iso_fast_path_agrees_with_dateutil():
    """The regex shortcut must never change a result compared to dateutil."""
    rng = random.Random(0)
    checked = 0
    while checked < 3000:
        value = random_iso(rng)
        if type_parser._ISO_8601.fullmatch(value):
            full_parse = type_parser._parse_datetime.__wrapped__(value)
            assert is_datetime(value) == full_parse, value
            checked += 1
