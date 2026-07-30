"""
prompts/promptv1.py
-------------------
STUDENT WORKFILE — edit only the prompt strings below.

Do not rename CATEGORIZATION_SYSTEM_PROMPT or CATEGORIZATION_USER_PROMPT.
Keep the {sender}, {subject}, {body} placeholders in the user prompt.

Goal for v1: better than weak.py (more valid category labels).
Run:  python run.py --prompts promptv1
"""

CATEGORIZATION_SYSTEM_PROMPT = """
<-- YOUR SYSTEM PROMPT GOES HERE (prompt v1) -->
"""

CATEGORIZATION_USER_PROMPT = """
<-- YOUR USER PROMPT GOES HERE (prompt v1) -->

From: {sender}
Subject: {subject}
Body:
{body}
"""
