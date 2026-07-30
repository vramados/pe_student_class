"""
judge/prompts.py
----------------
STUDENT WORK: write the LLM-as-a-judge prompts.

Your judge must return JSON matching JUDGE_OUTPUT_SCHEMA in lib/schemas.py:
{
  "label_quality": 1-5,         # integer
  "schema_compliance": 1-5,     # integer
  "business_risk": 1-5,         # integer
  "pass": true/false,           # boolean (not a string)
  "rationale": "..."            # short string
}

Available template fields for JUDGE_USER_PROMPT:
  {sender}, {subject}, {body}, {category}, {raw_response}
"""

from lib.schemas import VALID_CATEGORIES

# Allowed labels (for your prompt text):
# VALID_CATEGORIES

JUDGE_SYSTEM_PROMPT = """
<-- YOUR JUDGE SYSTEM PROMPT GOES HERE -->

Hints:
- Define the judge role and rubric.
- Require integer scores 1-5 (not words like high/low).
- Require a real JSON boolean for pass.
- Return ONLY JSON (no markdown fences).
"""

JUDGE_USER_PROMPT = """
<-- YOUR JUDGE USER PROMPT GOES HERE -->

You will receive values for:
From: {sender}
Subject: {subject}
Body:
{body}

Assigned category: {category}
Raw model response: {raw_response}
"""


def prompts_are_complete() -> bool:
    """Return False until students replace the placeholders."""
    markers = ("<-- YOUR JUDGE SYSTEM PROMPT GOES HERE -->", "<-- YOUR JUDGE USER PROMPT GOES HERE -->")
    blob = f"{JUDGE_SYSTEM_PROMPT}\n{JUDGE_USER_PROMPT}"
    return not any(m in blob for m in markers)
