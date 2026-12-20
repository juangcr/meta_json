"""Original recursive algorithms, used as the reference for the current ones.

Copied from meta_json 1.0.1. The only change: leaf types are delegated to the
current type_name, because datetime detection was improved on purpose (it has
its own tests); everything else checks traversal and output structure.
"""

from itertools import chain
from typing import Any

from meta_json.type_parser import type_name


def types(response: Any) -> Any:
    if isinstance(response, dict):
        return {k: types(v) for k, v in response.items()}
    elif isinstance(response, list):
        return [types(r) for r in response]
    else:
        return type_name(response)


def _hard_flatten(vals: list[Any]) -> list[Any]:
    flat_list = map(lambda x: _hard_flatten(x) if isinstance(x, list) else [x], vals)
    return [*chain(*flat_list)]


def attributes(response: Any) -> list[Any]:
    if isinstance(response, dict):
        return [list(response.keys()), attributes(list(response.values()))]
    elif isinstance(response, list):
        return _hard_flatten([attributes(r) for r in response])
    else:
        return []


def _soft_flatten(vals: list[Any]) -> list[Any]:
    new_list = map(lambda x: x if isinstance(x, list) else [x], vals)
    return [*chain(*new_list)]


def _layer_parser(response: Any) -> list[Any]:
    if isinstance(response, dict):
        return [[k, _layer_parser(v)] for k, v in response.items()]
    elif isinstance(response, list):
        return _soft_flatten([_layer_parser(r) for r in response])
    else:
        return []


def _layer_processing(parsed_layer: list[Any]) -> list[Any]:
    layers = []
    while len(parsed_layer) > 0:
        layers.append([p.pop(0) for p in parsed_layer if len(p) > 0])
        bring_next = [p[0] for p in parsed_layer if len(p) > 0]
        parsed_layer = [*chain(*filter(lambda x: x != [], bring_next))]
    return layers


def layers(response: Any) -> dict[str, Any]:
    processed = _layer_processing(_layer_parser(response))
    return {f"layer_{idx}": val for idx, val in enumerate(processed)}
