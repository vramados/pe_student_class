"""
run.py
------
CLI entry point for the student categorization lab (v2).

Usage (from pe_student/):
    python run.py
    python run.py --prompts prompt2
    python run.py --prompts prompt2 --structured
    python run.py --prompts prompt2 --structured --judge
    python run.py --prompts prompt2 --judge --limit 5

Layout:
  prompts/   student-editable categorization prompts
  judge/     LLM-as-a-judge prompts + evaluator
  lib/       shared client, schemas, data loading
  docs/      teaching markdown / slides
  sample_data/, output/
"""
from __future__ import annotations

import argparse
import importlib
import sys
from pathlib import Path

import pandas as pd
from rich.console import Console
from rich.table import Table
from rich.text import Text
from tqdm import tqdm

from judge.evaluate import judge_results, print_judge_table
from lib.data_loader import load_yesterday_emails
from lib.llm_client import LLMClient, LLMConfigError, load_llm_config
from lib.schema_utils import SchemaValidationError, parse_and_validate
from lib.schemas import (
    CATEGORY_OUTPUT_SCHEMA,
    NO_VALID_CATEGORY,
    STRUCTURED_CATEGORY_INSTRUCTION,
    VALID_CATEGORIES,
)

console = Console()

OUTPUT_DIR = Path(__file__).resolve().parent / "output"
# "prompts" kept as alias for weak (older docs/commands)
# Students start with weak.py; they may add prompts/<name>.py and pass --prompts <name>
ALLOWED_PROMPT_MODULES = None  # None => any prompts/*.py module

CATEGORY_COLORS = {
    "Urgent & High-Priority Emails": "bold red",
    "Deadline-Driven Emails": "bold dark_orange",
    "Routine Updates & Check-ins": "bold cyan",
    "Non-Urgent Informational Emails": "bold blue",
    "Personal & Social Emails": "bold magenta",
    "Spam/Unimportant Emails": "bold bright_black",
    NO_VALID_CATEGORY: "bold yellow",
}


def _available_prompt_modules() -> list[str]:
    prompts_dir = Path(__file__).resolve().parent / "prompts"
    names = sorted(
        p.stem
        for p in prompts_dir.glob("*.py")
        if p.stem != "__init__"
    )
    return names


def load_prompt_module(name: str):
    module_name = name[:-3] if name.endswith(".py") else name
    # Backward-compatible alias
    file_stem = "weak" if module_name == "prompts" else module_name
    available = _available_prompt_modules()
    if file_stem not in available:
        raise ValueError(
            f"Unknown prompts module {name!r}. "
            f"Available under prompts/: {', '.join(available) or '(none)'}. "
            "Create prompts/<name>.py with CATEGORIZATION_SYSTEM_PROMPT and "
            "CATEGORIZATION_USER_PROMPT."
        )
    mod = importlib.import_module(f"prompts.{file_stem}")
    try:
        system_prompt = mod.CATEGORIZATION_SYSTEM_PROMPT
        user_prompt = mod.CATEGORIZATION_USER_PROMPT
    except AttributeError as exc:
        raise ValueError(
            f"prompts/{file_stem}.py must define CATEGORIZATION_SYSTEM_PROMPT and "
            "CATEGORIZATION_USER_PROMPT"
        ) from exc
    return file_stem, system_prompt, user_prompt


def normalize_label(raw: str) -> tuple[str, str]:
    text = (raw or "").strip()
    if not text:
        return NO_VALID_CATEGORY, raw
    if text in VALID_CATEGORIES:
        return text, raw
    cleaned = text.strip().strip('"').strip("'").rstrip(".").strip()
    if cleaned in VALID_CATEGORIES:
        return cleaned, raw
    first_line = cleaned.splitlines()[0].strip()
    if first_line in VALID_CATEGORIES:
        return first_line, raw
    return NO_VALID_CATEGORY, raw


def normalize_structured_label(raw: str) -> tuple[str, str, bool]:
    try:
        data = parse_and_validate(raw, CATEGORY_OUTPUT_SCHEMA)
        return str(data["category"]), raw, True
    except SchemaValidationError:
        label, _ = normalize_label(raw)
        return label, raw, False


def categorize_emails(
    client: LLMClient,
    yesterday_emails,
    system_prompt: str,
    user_prompt_template: str,
    limit: int | None = None,
    structured: bool = False,
) -> pd.DataFrame:
    rows = []
    subset = yesterday_emails if limit is None else yesterday_emails.head(limit)
    effective_system = system_prompt
    if structured:
        effective_system = system_prompt.rstrip() + "\n\n" + STRUCTURED_CATEGORY_INSTRUCTION

    for email_id, row in tqdm(subset.iterrows(), total=len(subset), desc="Categorizing"):
        user_prompt = user_prompt_template.format(
            sender=row["sender"],
            subject=row["subject"],
            body=row["body"],
        )
        try:
            raw = client.complete(effective_system, user_prompt)
        except Exception as exc:  # noqa: BLE001
            raw = f"[LLM call failed: {exc}]"

        if structured:
            label, raw_text, schema_ok = normalize_structured_label(raw)
        else:
            label, raw_text = normalize_label(raw)
            schema_ok = None

        rows.append(
            {
                "email_id": email_id,
                "sender": row["sender"],
                "subject": row["subject"],
                "category": label,
                "raw_response": raw_text,
                "category_schema_ok": schema_ok,
            }
        )

    return pd.DataFrame(rows)


def build_counts(results: pd.DataFrame) -> pd.DataFrame:
    counts = results["category"].value_counts()
    ordered = VALID_CATEGORIES + [NO_VALID_CATEGORY]
    rows = [{"category": name, "count": int(counts.get(name, 0))} for name in ordered]
    return pd.DataFrame(rows)


def _truncate(text: str, width: int) -> str:
    text = (text or "").replace("\n", " ").strip()
    if len(text) <= width:
        return text
    return text[: max(0, width - 3)] + "..."


def _category_text(category: str) -> Text:
    return Text(str(category), style=CATEGORY_COLORS.get(category, "white"))


def print_tables(
    results: pd.DataFrame,
    counts: pd.DataFrame,
    prompts_name: str,
    structured: bool,
) -> None:
    title = f"Categorization results | prompts={prompts_name}"
    if structured:
        title += " | structured JSON"

    results_table = Table(
        title=title,
        show_header=True,
        header_style="bold",
        row_styles=["none", "dim"],
        expand=True,
    )
    results_table.add_column("ID", style="bold", justify="right", no_wrap=True)
    results_table.add_column("Subject", overflow="fold")
    results_table.add_column("Category", overflow="fold")
    if structured:
        results_table.add_column("Schema OK", justify="center")
    results_table.add_column("Raw preview (invalid only)", overflow="fold")

    for _, row in results.iterrows():
        category = str(row["category"])
        raw_preview = (
            _truncate(str(row["raw_response"]), 48)
            if category == NO_VALID_CATEGORY
            else ""
        )
        values = [
            str(row["email_id"]),
            _truncate(str(row["subject"]), 56),
            _category_text(category),
        ]
        if structured:
            ok = row.get("category_schema_ok")
            values.append("[green]Y[/green]" if ok else "[red]N[/red]")
        values.append(raw_preview)
        results_table.add_row(*values)

    counts_table = Table(title="Category counts", show_header=True, header_style="bold")
    counts_table.add_column("Category")
    counts_table.add_column("Count", justify="right")
    for _, row in counts.iterrows():
        counts_table.add_row(_category_text(str(row["category"])), str(int(row["count"])))

    console.print()
    console.print(results_table)
    console.print()
    console.print(counts_table)

    valid = int((results["category"] != NO_VALID_CATEGORY).sum())
    pct = (100.0 * valid / len(results)) if len(results) else 0.0
    console.print(
        f"\nTotal emails categorized: {len(results)} | "
        f"Valid category match rate: {valid}/{len(results)} ({pct:.0f}%)"
    )
    if structured and "category_schema_ok" in results.columns:
        schema_ok = int(results["category_schema_ok"].fillna(False).astype(bool).sum())
        console.print(f"JSON Schema valid rate: {schema_ok}/{len(results)}")

    invalid = int(counts.loc[counts["category"] == NO_VALID_CATEGORY, "count"].sum())
    if invalid:
        console.print(
            f"[yellow]Tip:[/yellow] {invalid} email(s) did not match VALID_CATEGORIES. "
            "Improve prompts under [bold]prompts/[/bold], then retry with [bold]--structured[/bold]."
        )
    else:
        console.print(
            "[green]All emails mapped to a valid category label.[/green] "
            "Optional stretch: complete [bold]judge/prompts.py[/bold] + [bold]judge/evaluate.py[/bold], then run with [bold]--judge[/bold]."
        )


def _safe_filename_part(value: str) -> str:
    text = (value or "unknown").strip()
    for ch in '\\/:*?"<>| ':
        text = text.replace(ch, "-")
    while "--" in text:
        text = text.replace("--", "-")
    return text.strip("-._") or "unknown"


def output_prefix(provider: str, model: str) -> str:
    return f"{_safe_filename_part(provider)}-{_safe_filename_part(model)}-"


def save_outputs(
    results: pd.DataFrame,
    counts: pd.DataFrame,
    provider: str,
    model: str,
    out_dir: Path | None = None,
    judged: pd.DataFrame | None = None,
) -> list[Path]:
    destination = out_dir or OUTPUT_DIR
    destination.mkdir(parents=True, exist_ok=True)
    prefix = output_prefix(provider, model)
    paths = []
    results_csv = destination / f"{prefix}categorization_results.csv"
    counts_csv = destination / f"{prefix}category_counts.csv"
    results.to_csv(results_csv, index=False)
    counts.to_csv(counts_csv, index=False)
    paths.extend([results_csv, counts_csv])
    if judged is not None:
        judge_csv = destination / f"{prefix}judge_scores.csv"
        judged.to_csv(judge_csv, index=False)
        paths.append(judge_csv)
    return paths


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Yesterbox email categorization lab v2 "
        "(prompts/, structured JSON, optional LLM judge)."
    )
    parser.add_argument(
        "--prompts",
        type=str,
        default="weak",
        help="Prompt module under prompts/ (default: weak). Add your own prompts/<name>.py",
    )
    parser.add_argument(
        "--structured",
        action="store_true",
        help="Require categorization output as JSON matching CATEGORY_OUTPUT_SCHEMA.",
    )
    parser.add_argument(
        "--judge",
        action="store_true",
        help="After categorization, run LLM-as-a-judge scoring (JSON Schema).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Only process the first N yesterday emails (faster while iterating).",
    )
    parser.add_argument(
        "--out-dir",
        type=str,
        default=None,
        help="Optional output folder (default: pe_student/output).",
    )
    args = parser.parse_args(argv)
    out_dir = Path(args.out_dir) if args.out_dir else OUTPUT_DIR

    try:
        prompts_name, system_prompt, user_prompt = load_prompt_module(args.prompts)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    try:
        config = load_llm_config()
        client = LLMClient(config)
    except LLMConfigError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    console.print(
        f"LLM ready | provider={config['provider']} | model={config['model']} | "
        f"base={config['api_base'] or '(default)'} | "
        f"auth={'yes' if config['api_key'] else 'no (empty key)'}"
    )
    console.print(
        f"Using prompt module: prompts/{prompts_name}.py | "
        f"structured={args.structured} | judge={args.judge}"
    )

    _, yesterday = load_yesterday_emails()
    console.print(f"Loaded {len(yesterday)} yesterday emails (date filter: 2/10/2026).")

    results = categorize_emails(
        client,
        yesterday,
        system_prompt=system_prompt,
        user_prompt_template=user_prompt,
        limit=args.limit,
        structured=args.structured,
    )
    counts = build_counts(results)
    print_tables(results, counts, prompts_name, structured=args.structured)

    judged = None
    if args.judge:
        try:
            judged = judge_results(client, results, yesterday, limit=args.limit)
            print_judge_table(judged)
        except (NotImplementedError, RuntimeError) as exc:
            console.print(f"[yellow]Judge not ready:[/yellow] {exc}")
            console.print(
                "Complete [bold]judge/prompts.py[/bold] and "
                "[bold]score_one_email()[/bold] in [bold]judge/evaluate.py[/bold]."
            )
            return 2

    paths = save_outputs(
        results,
        counts,
        provider=config["provider"],
        model=config["model"],
        out_dir=out_dir,
        judged=judged,
    )
    console.print("\n=== Saved for scrolling / Excel ===")
    for path in paths:
        console.print(f"  {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
