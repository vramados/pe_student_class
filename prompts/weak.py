"""
prompts/weak.py
----------
EDIT THIS FILE. This is where your prompt-engineering work happens.

Starter prompts are intentionally weak: they mention priority but do NOT list the
exact category names or force a strict one-label response. Your first runs will
often produce labels the validator cannot match (shown as NO_VALID_CATEGORY).

Goal: iterate until most yesterday emails map cleanly to one of VALID_CATEGORIES
(see run.py).
"""

# Allowed labels live in run.py as VALID_CATEGORIES. Your prompts should eventually
# tell the model to output EXACTLY one of those strings and nothing else.

CATEGORIZATION_SYSTEM_PROMPT = """
You help a program manager triage their email inbox by priority.

Read each email and decide how important or time-sensitive it seems.
Think about whether it feels urgent, deadline-related, routine, informational,
personal, or unimportant.
"""

CATEGORIZATION_USER_PROMPT = """
Classify the email below by priority / importance.

From: {sender}
Subject: {subject}
Body:
{body}

What kind of email is this? Give a short priority category label.
"""
