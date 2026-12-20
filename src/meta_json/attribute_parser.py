from typing import Any

from meta_json._walk import iter_dicts


class AttributesParser:
    """Attribute parser class"""

    def attribute_parser(self, response: Any) -> list[Any]:
        """Given a JSON response, create a list grouping its attributes.

        Attributes
        ----------
        response:
            Deserialized JSON response, could be total or partial.

        Returns
        -------
        list
            List with grouped keys lists [primary keys, subkeys].

        Raises
        ------
        ValueError
            If the response contains a circular reference.
        """
        nested = iter_dicts(response)
        if isinstance(response, dict):
            next(nested)  # The root itself holds the primary keys.
            return [list(response), [k for _, d in nested for k in d]]
        return [k for _, d in nested for k in d]
