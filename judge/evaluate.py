"""
judge/evaluate.py
-----------------
STUDENT FRAMEWORK: LLM-as-a-judge evaluation loop.

Provided for you:
- CLI wiring via `python run.py --judge`
- JSON Schema: lib/schemas.py -> JUDGE_OUTPUT_SCHEMA
- Table printing helpers

Your job:
1. Complete judge/prompts.py
2. Finish score_one_email() below (call the LLM, validate JSON, return a row dict)
"""
from __future__ import annotations

import pandas as pd
from rich.console import Console
from rich.table import Table
from tqdm import tqdm

from judge.prompts import (
    JUDGE_SYSTEM_PROMPT,
    JUDGE_USER_PROMPT,
    prompts_are_complete,
)
from lib.llm_client import LLMClient
from lib.schema_utils import SchemaValidationError, parse_and_validate
from lib.schemas import JUDGE_OUTPUT_SCHEMA, NO_VALID_CATEGORY

console = Console()


def score_one_email(
    client: LLMClient,
    *,
    email_id,
    sender: str,
    subject: str,
    body: str,
    category: str,
    raw_response: str,
) -> dict:
    """
    TODO (student): implement one judge call.

    Expected return keys:
      email_id, subject, category,
      label_quality, schema_compliance, business_risk, pass, rationale,
      judge_schema_ok (bool), judge_raw_response (str)

    Suggested steps:
      1) Format JUDGE_USER_PROMPT with sender/subject/body/category/raw_response
      2) raw = client.complete(JUDGE_SYSTEM_PROMPT, user_prompt)
      3) judged = parse_and_validate(raw, JUDGE_OUTPUT_SCHEMA, coerce_judge=True)
      4) Build and return the result dict
    """
    raise NotImplementedError(
        "Complete score_one_email() in judge/evaluate.py "
        "(and fill in judge/prompts.py) before using --judge."
    )


def judge_results(
    client: LLMClient,
    results: pd.DataFrame,
    yesterday_emails: pd.DataFrame,
    limit: int | None = None,
) -> pd.DataFrame:
    """Framework loop — calls your score_one_email() for each row."""
    if not prompts_are_complete():
        raise RuntimeError(
            "judge/prompts.py still contains placeholders. "
            "Write JUDGE_SYSTEM_PROMPT and JUDGE_USER_PROMPT first."
        )

    subset = results if limit is None else results.head(limit)
    body_map = {}
    if "body" in yesterday_emails.columns:
        body_map = yesterday_emails["body"].to_dict()

    rows = []
    for _, row in tqdm(subset.iterrows(), total=len(subset), desc="Judging"):
        email_id = row["email_id"]
        try:
            scored = score_one_email(
                client,
                email_id=email_id,
                sender=str(row.get("sender", "")),
                subject=str(row.get("subject", "")),
                body=str(body_map.get(email_id, "")),
                category=str(row.get("category", NO_VALID_CATEGORY)),
                raw_response=str(row.get("raw_response", "")),
            )
            rows.append(scored)
        except NotImplementedError:
            raise
        except (SchemaValidationError, Exception) as exc:  # noqa: BLE001
            rows.append(
                {
                    "email_id": email_id,
                    "subject": row.get("subject", ""),
                    "category": row.get("category", ""),
                    "label_quality": None,
                    "schema_compliance": None,
                    "business_risk": None,
                    "pass": None,
                    "rationale": f"[judge failed: {exc}]",
                    "judge_schema_ok": False,
                    "judge_raw_response": str(exc),
                }
            )
    return pd.DataFrame(rows)


def print_judge_table(judged: pd.DataFrame) -> None:
    """Provided display helper — you do not need to change this."""
    table = Table(
        title="LLM-as-a-judge scores",
        show_header=True,
        header_style="bold",
        row_styles=["none", "dim"],
        expand=True,
    )
    table.add_column("ID", justify="right", no_wrap=True)
    table.add_column("Category", overflow="fold")
    table.add_column("Quality", justify="right")
    table.add_column("Schema", justify="right")
    table.add_column("Risk", justify="right")
    table.add_column("Pass", justify="center")
    table.add_column("Rationale", overflow="fold")

    for _, row in judged.iterrows():
        passed = row.get("pass")
        if passed is True:
            pass_txt = "[green]Y[/green]"
        elif passed is False:
            pass_txt = "[red]N[/red]"
        else:
            pass_txt = "[yellow]?[/yellow]"

        def _cell(key: str) -> str:
            val = row.get(key)
            if val is None or (isinstance(val, float) and pd.isna(val)):
                return ""
            try:
                return str(int(val))
            except (TypeError, ValueError):
                return str(val)

        table.add_row(
            str(row.get("email_id", "")),
            str(row.get("category", "")),
            _cell("label_quality"),
            _cell("schema_compliance"),
            _cell("business_risk"),
            pass_txt,
            str(row.get("rationale", ""))[:80],
        )

    console.print()
    console.print(table)
    if len(judged):
        ok = int(judged.get("judge_schema_ok", pd.Series(dtype=bool)).fillna(False).astype(bool).sum())
        passed = int(judged.get("pass", pd.Series(dtype=bool)).fillna(False).astype(bool).sum())
        console.print(
            f"Judge schema-valid: {ok}/{len(judged)} | "
            f"Judge pass=true: {passed}/{len(judged)}"
        )
