"""
data_loader.py
--------------
Load the BrightPath sample inbox and apply the Yesterbox date filter.
Yesterday is fixed to 2/10/2026 for this teaching dataset.
"""
from pathlib import Path

import pandas as pd

YESTERDAY = "2/10/2026"
DEFAULT_CSV = Path(__file__).resolve().parent.parent / "sample_data" / "BrightPath_emails.csv"


def load_yesterday_emails(csv_path: str | Path | None = None):
    """Return (full_df, yesterday_df). yesterday_df has a blank category column."""
    path = Path(csv_path) if csv_path else DEFAULT_CSV
    if not path.exists():
        raise FileNotFoundError(
            f"Could not find sample inbox at {path}. "
            "Make sure sample_data/BrightPath_emails.csv is present."
        )

    df = pd.read_csv(path)
    if "email_id" in df.columns:
        df = df.set_index("email_id")

    yesterday = df[df["date_received"] == YESTERDAY].copy()
    yesterday["category"] = None
    return df, yesterday
