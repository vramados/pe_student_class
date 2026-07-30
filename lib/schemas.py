"""
schemas.py
----------
JSON Schema contracts for structured categorization and LLM-as-a-judge outputs.
"""
from __future__ import annotations

VALID_CATEGORIES = [
    "Urgent & High-Priority Emails",
    "Deadline-Driven Emails",
    "Routine Updates & Check-ins",
    "Non-Urgent Informational Emails",
    "Personal & Social Emails",
    "Spam/Unimportant Emails",
]

NO_VALID_CATEGORY = "NO_VALID_CATEGORY"

# Pipeline model must return this object when --structured is on.
CATEGORY_OUTPUT_SCHEMA: dict = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "CategoryOutput",
    "type": "object",
    "additionalProperties": False,
    "required": ["category"],
    "properties": {
        "category": {
            "type": "string",
            "enum": VALID_CATEGORIES,
            "description": "Exactly one allowed category label.",
        }
    },
}

# Judge model must return this object when --judge is on.
JUDGE_OUTPUT_SCHEMA: dict = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "JudgeOutput",
    "type": "object",
    "additionalProperties": False,
    "required": [
        "label_quality",
        "schema_compliance",
        "business_risk",
        "pass",
        "rationale",
    ],
    "properties": {
        "label_quality": {
            "type": "integer",
            "minimum": 1,
            "maximum": 5,
            "description": "1=wrong label, 5=clearly correct for the email.",
        },
        "schema_compliance": {
            "type": "integer",
            "minimum": 1,
            "maximum": 5,
            "description": "1=unusable format, 5=exact allowed label / valid structured output.",
        },
        "business_risk": {
            "type": "integer",
            "minimum": 1,
            "maximum": 5,
            "description": "1=safe to automate, 5=high risk if automated (wrong urgency/spam).",
        },
        "pass": {
            "type": "boolean",
            "description": "True only if you would accept this label for production triage.",
        },
        "rationale": {
            "type": "string",
            "minLength": 1,
            "maxLength": 400,
            "description": "One or two sentences explaining the scores.",
        },
    },
}

STRUCTURED_CATEGORY_INSTRUCTION = """
Return ONLY a JSON object that matches this schema (no markdown fences, no commentary):
{"category": "<one of the exact category strings>"}
"""
