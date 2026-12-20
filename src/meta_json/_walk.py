"""Iterative traversal shared by the parsers (no recursion limit on depth)."""

from collections.abc import Iterator
from typing import Any


def iter_dicts(response: Any) -> Iterator[tuple[int, dict[Any, Any]]]:
    """Yield every dict in a deserialized JSON as (depth, dict), in pre-order.

    Depth counts nested dicts only: lists are transparent, so the items of a
    list have the same depth as the list itself. The root dict has depth 0.

    Raises
    ------
    ValueError
        If the response contains a circular reference.
    """
    if isinstance(response, dict):
        yield 0, response
        stack: list[tuple[Iterator[Any], int, int]] = [
            (iter(response.values()), 1, id(response))
        ]
    elif isinstance(response, list):
        stack = [(iter(response), 0, id(response))]
    else:
        return
    # Containers on the path from the root to the current node.
    on_path = {id(response)}
    while stack:
        children, depth, _ = stack[-1]
        for child in children:
            if isinstance(child, (dict, list)):
                if id(child) in on_path:
                    raise ValueError("Circular reference detected")
                on_path.add(id(child))
                if isinstance(child, dict):
                    yield depth, child
                    stack.append((iter(child.values()), depth + 1, id(child)))
                else:
                    stack.append((iter(child), depth, id(child)))
                break  # Descend first; this level resumes afterwards.
        else:
            on_path.discard(stack.pop()[2])
