"""
schema_utils.py
---------------
Extract JSON from LLM text and validate against JSON Schema.
"""
from __future__ import annotations

import json
import re
from typing import Any

from jsonschema import Draft202012Validator


class SchemaValidationError(ValueError):
    """Raised when LLM output is not valid JSON for the expected schema."""


def extract_json_object(text: str) -> dict[str, Any]:
    """Parse a JSON object from raw model text (tolerates optional ``` fences)."""
    raw = (text or "").strip()
    if not raw:
        raise SchemaValidationError("Empty model response; expected a JSON object.")

    if raw.startswith("```"):
        raw = re.sub(r"^```(?:json)?\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw)
        raw = raw.strip()

    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", raw, flags=re.DOTALL)
        if not match:
            raise SchemaValidationError(
                f"Could not parse JSON object from response: {raw[:200]!r}"
            )
        try:
            data = json.loads(match.group(0))
        except json.JSONDecodeError as exc:
            raise SchemaValidationError(
                f"Invalid JSON object: {exc}. Response preview: {raw[:200]!r}"
            ) from exc

    if not isinstance(data, dict):
        raise SchemaValidationError(
            f"Expected a JSON object, got {type(data).__name__}."
        )
    return data


def validate_against_schema(data: dict[str, Any], schema: dict) -> dict[str, Any]:
    validator = Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(data), key=lambda e: list(e.path))
    if errors:
        msgs = "; ".join(
            f"{'/'.join(str(p) for p in err.path) or '<root>'}: {err.message}"
            for err in errors[:5]
        )
        raise SchemaValidationError(f"JSON Schema validation failed: {msgs}")
    return data


_WORD_SCORE = {
    "1": 1,
    "2": 2,
    "3": 3,
    "4": 4,
    "5": 5,
    "very low": 1,
    "low": 2,
    "medium": 3,
    "med": 3,
    "moderate": 3,
    "high": 4,
    "very high": 5,
    "poor": 1,
    "fair": 2,
    "good": 4,
    "excellent": 5,
    "bad": 1,
    "ok": 3,
    "false": 1,
    "true": 5,
    "no": 1,
    "yes": 5,
}


def _coerce_score(value: Any, field: str) -> int:
    # bool must be checked before int (bool subclass of int)
    if isinstance(value, bool):
        return 5 if value else 1
    if isinstance(value, int):
        return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, str):
        key = value.strip().lower()
        if key in _WORD_SCORE:
            return _WORD_SCORE[key]
        try:
            num = float(key)
            if num.is_integer():
                return int(num)
        except ValueError:
            pass
    raise SchemaValidationError(
        f"{field}: expected integer 1-5 (or high/medium/low), got {value!r}"
    )


def _coerce_bool(value: Any, field: str) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, int) and value in (0, 1):
        return bool(value)
    if isinstance(value, str):
        key = value.strip().lower()
        if key in ("true", "yes", "y", "1", "pass"):
            return True
        if key in ("false", "no", "n", "0", "fail"):
            return False
    raise SchemaValidationError(f"{field}: expected boolean, got {value!r}")


def coerce_judge_output(data: dict[str, Any]) -> dict[str, Any]:
    """
    Normalize common near-miss judge outputs before schema validation.

    Models often return "high"/"true" instead of 1-5 integers / real booleans.
    """
    out = dict(data)
    for field in ("label_quality", "schema_compliance", "business_risk"):
        if field in out:
            out[field] = _coerce_score(out[field], field)
    if "pass" in out:
        out["pass"] = _coerce_bool(out["pass"], "pass")
    if "rationale" in out and out["rationale"] is not None:
        out["rationale"] = str(out["rationale"]).strip()
    return out


def parse_and_validate(
    text: str,
    schema: dict,
    *,
    coerce_judge: bool = False,
) -> dict[str, Any]:
    data = extract_json_object(text)
    if coerce_judge:
        data = coerce_judge_output(data)
    return validate_against_schema(data, schema)
