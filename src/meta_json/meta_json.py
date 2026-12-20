from typing import Any

from meta_json.attribute_parser import AttributesParser
from meta_json.layer_parser import LayersParser
from meta_json.stats_parser import Stats, StatsParser
from meta_json.type_parser import TypesParser


class MetaJson:
    """MetaJson main module."""

    def __init__(self, response: dict[Any, Any] | list[Any]):
        """Run all parsers in constructor."""
        self.response = response

    def attributes(self) -> list[Any]:
        """Return attributes result."""
        ap = AttributesParser()
        return ap.attribute_parser(self.response)

    def layers(self) -> dict[str, list[Any]]:
        """Return layers result."""
        return LayersParser.layers(self.response)

    def types(self) -> Any:
        """Return types result."""
        tp = TypesParser()
        return tp.type_parser(self.response)

    def stats(self) -> Stats:
        """Return statistics per attribute path, printed as a table."""
        return StatsParser.stats_parser(self.response)
