from __future__ import annotations

import json
from typing import Any

from aksis.inference.errors import StructuredOutputError


class StructuredOutputHandler:
    """Minimal schema-first validator/repairer for local model JSON outputs."""

    def parse_and_validate(self, text: str, schema: dict[str, Any]) -> dict[str, Any]:
        parsed = self._parse_json(text)
        if parsed is None:
            parsed = self._attempt_repair(text)
        if parsed is None or not isinstance(parsed, dict):
            raise StructuredOutputError("Could not parse model output as JSON object.")
        self._validate_minimal_schema(parsed, schema)
        return parsed

    def _parse_json(self, text: str) -> Any | None:
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return None

    def _attempt_repair(self, text: str) -> Any | None:
        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end == -1 or end <= start:
            return None
        try:
            return json.loads(text[start : end + 1])
        except json.JSONDecodeError:
            return None

    def _validate_minimal_schema(self, data: dict[str, Any], schema: dict[str, Any]) -> None:
        expected_type = schema.get("type")
        if expected_type and expected_type != "object":
            raise StructuredOutputError("Top-level schema type must be object.")

        required = schema.get("required", [])
        for key in required:
            if key not in data:
                raise StructuredOutputError(f"Missing required field: {key}")

        properties = schema.get("properties", {})
        for key, prop in properties.items():
            if key not in data:
                continue
            self._validate_type(key, data[key], prop.get("type"))

    def _validate_type(self, key: str, value: Any, expected: str | None) -> None:
        if expected is None:
            return
        type_map = {
            "string": str,
            "number": (int, float),
            "integer": int,
            "boolean": bool,
            "object": dict,
            "array": list,
        }
        target = type_map.get(expected)
        if target is None:
            return
        if not isinstance(value, target):
            raise StructuredOutputError(f"Invalid type for '{key}', expected {expected}.")
