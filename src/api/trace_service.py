"""Trace explorer query helpers."""

from typing import Any, Dict, List, Optional


MAX_FILTER_DEPTH = 5


class TraceFilterDepthError(ValueError):
    """Raised when a trace query filter is nested too deeply."""


def validate_filter_depth(
    value: Any,
    max_depth: int = MAX_FILTER_DEPTH,
) -> None:
    def walk(node: Any, depth: int) -> None:
        if depth > max_depth:
            raise TraceFilterDepthError(
                "trace filters cannot be nested deeper than "
                f"{max_depth} levels"
            )
        if isinstance(node, dict):
            for child in node.values():
                walk(child, depth + 1)
            return
        if isinstance(node, list):
            for child in node:
                walk(child, depth + 1)
            return
        if node is not None and not isinstance(node, (str, int, float, bool)):
            raise ValueError(
                "trace filters must contain JSON-compatible values"
            )

    walk(value, 0)


class TraceQueryService:
    def __init__(
        self,
        records: Optional[List[Dict[str, Any]]] = None,
    ):
        self._records = records or []

    def query(
        self,
        filters: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        if filters is None:
            filters = {}
        if not isinstance(filters, dict):
            raise ValueError("trace filters must be an object")

        validate_filter_depth(filters)
        return list(self._load_records(filters))

    def _load_records(self, filters: Dict[str, Any]) -> List[Dict[str, Any]]:
        if not filters:
            return self._records

        return [
            record
            for record in self._records
            if self._matches(record, filters)
        ]

    def _matches(
        self,
        record: Dict[str, Any],
        filters: Dict[str, Any],
    ) -> bool:
        for key, expected in filters.items():
            if isinstance(expected, dict):
                nested = record.get(key)
                if not isinstance(nested, dict) or not self._matches(
                    nested,
                    expected,
                ):
                    return False
            elif record.get(key) != expected:
                return False
        return True
