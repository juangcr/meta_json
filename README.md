# meta_json

Given a JSON response as a dictionary, extract the metadata such as its structure and data model. 


## Introduction

This package is intended to help with JSON analysis by extracting its metadata and ease the data modeling tasks regularly used in design of databases, data catalogs, data warehouses, APIs, etc. 


## Installation

This package is available in PyPI and GitHub. Just run:

```python
  pip install meta-json
```

Or clone the repository:

```console
  git clone https://github.com/juangcr/meta_json.git 
  cd meta_json
  python setup.py install
```

## Usage

```python
from meta_json import MetaJson

your_json_data_as_dict = {
    "name": "John Doe",
    "contact": "john_doe[at]mailnet",
    "status": {
        "start_date": "1970-01-01",
        "active": "true",
        "credits": {"due": 10, "remaining": 90},
    },
}

meta = MetaJson(your_json_data_as_dict)

meta.types()  # Returns every data type available.
```

```console
  {
    "name": "str",
    "contact": "str", 
    "status": {
      "start_date": "datetime",
      "active": "str",
      "credits": {
        "due": "int",
        "remaining": "int"
        }
    }
  }
```

Datetime recognition is powered by [python-dateutil](https://pypi.org/project/python-dateutil/) and validates
real calendar dates (e.g. `2023-02-31` is a `str`). Among others, it recognizes:

- ISO 8601 / RFC 3339: `2014-12-19`, `2014-12-19T13:50:51.644Z`, `2014-12-19T13:50:51+05:30`
- Numeric dates with `-`, `/` or `.`, day- or month-first: `19/12/2014`, `12-19-2014`, `19.12.2014`, `2014/12/19`
- Month names and RFC 2822: `Dec 19, 2014`, `19 December 2014`, `Fri, 19 Dec 2014 13:50:51 +0000`
- Any of the above followed by a time and/or a time zone (`12-23-2014 12:34:56 EST`)

To avoid false positives, a string is only a `datetime` when it explicitly holds a year (4 digits),
a month and a day: `"1970"`, `"December 2014"`, `"20141219"` (digits only) or `"1.2.3"` stay `str`.

```python
# Returns a list with two elements: the grouped main keys
# and the rest of the subkeys alltogether.
meta.attributes()
```

```console
  [
    [
      "name",
      "contact",
      "status"
    ],
    [
      "start_date",
      "active",
      "credits",
      "due",
      "remaining"
    ]
  ]
```

```python
meta.layers()  # Returns all keys grouped by layer depth.
```

```console
  {
    "layer_0" :[
      "name",
      "contact",
      "status"
    ],
    "layer_1": [
      "start_date",
      "active",
      "credits"
    ],
    "layer_2": [
      "due",
      "remaining"
    ]
  ]
```

```python
meta.stats()  # Returns statistics per attribute, displayed like pandas.
```

```console
                             dtype  count  nulls  unique  min  max
name                           str      1      0       1
contact                        str      1      0       1
status                        dict      1      0
status.start_date         datetime      1      0       1
status.active                  str      1      0       1
status.credits                dict      1      0
status.credits.due             int      1      0       1   10   10
status.credits.remaining       int      1      0       1   90   90
```

Nested attributes are joined with `.` and list items are marked with `[]`, so values from every
item of a list are aggregated under the same attribute (e.g. `users[].name`). The columns are:

- `dtype`: type names of the non-null values, most frequent first and joined by `|` when mixed (e.g. `int|str`).
- `count` / `nulls`: number of non-null / null values.
- `unique`: number of distinct non-null values (empty for dicts and lists).
- `min` / `max`: smallest and largest number (empty for non-numeric attributes).

The result is a mapping of attribute to statistics (`meta.stats()["status.credits.due"].max`)
and `meta.stats().to_dict()` returns plain dictionaries, e.g. to build a DataFrame:

```python
import pandas as pd

pd.DataFrame.from_dict(meta.stats().to_dict(), orient="index")
```

All methods walk the JSON iteratively, so deeply nested documents are supported.
