"""
prompts/promptv2.py
-------------------
STUDENT WORKFILE — edit only the prompt strings below.

Do not rename CATEGORIZATION_SYSTEM_PROMPT or CATEGORIZATION_USER_PROMPT.
Keep the {sender}, {subject}, {body} placeholders in the user prompt.

Goal for v2: strong, reliable categorization (exact category names, clear rules).
Run:  python run.py --prompts promptv2
"""

CATEGORIZATION_SYSTEM_PROMPT = """
<-- YOUR SYSTEM PROMPT GOES HERE (prompt v2) -->
"""

CATEGORIZATION_USER_PROMPT = """
<-- YOUR USER PROMPT GOES HERE (prompt v2) -->

From: {sender}
Subject: {subject}
Body:
{body}
"""
