"""
import_competitors.py: validate and normalise the hand-collected competitor CSV.

Reads data/real/competitor_ads.csv when it exists and returns a clean frame
plus a short report. When the file is absent, the caller falls back to the
simulated set, and the app says which one is in use.

What this does, in order:
  1. check the required columns are present
  2. trim whitespace from every text cell
  3. parse dates in DD/MM/YYYY or YYYY-MM-DD
  4. drop exact duplicate rows and rows missing a brand or a start date
  5. fill missing tags with the tagger
  6. compute days_live = snapshot_date - start_date
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field

import pandas as pd

import tag_creatives

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REAL_CSV = os.path.join(ROOT, "data", "real", "competitor_ads.csv")
SIM_CSV = os.path.join(ROOT, "data", "simulated", "competitor_ads.csv")

REQUIRED_COLUMNS = [
    "snapshot_date",
    "brand",
    "page_name",
    "ad_library_id",
    "start_date",
    "platforms",
    "format",
    "language",
    "hook_type",
    "offer_type",
    "discount_pct",
    "occasion",
    "headline",
    "primary_text",
    "landing_domain",
    "is_active",
]

TEXT_COLUMNS = [c for c in REQUIRED_COLUMNS if c != "discount_pct"]


class MissingColumns(ValueError):
    """Raised when the CSV does not carry the columns the app needs."""


@dataclass
class ImportReport:
    source: str
    rows_read: int = 0
    rows_kept: int = 0
    dropped: dict[str, int] = field(default_factory=dict)
    tags_filled: dict[str, int] = field(default_factory=dict)
    brands: int = 0
    snapshot_date: str | None = None

    def lines(self) -> list[str]:
        out = [
            f"competitor ads: source={self.source}",
            f"  rows read   {self.rows_read}",
            f"  rows kept   {self.rows_kept} across {self.brands} brands",
        ]
        if self.snapshot_date:
            out.append(f"  snapshot    {self.snapshot_date}")
        for reason, n in self.dropped.items():
            if n:
                out.append(f"  dropped {n:>4}  {reason}")
        for col, n in self.tags_filled.items():
            if n:
                out.append(f"  filled  {n:>4}  missing {col} via tagger")
        if not any(self.dropped.values()):
            out.append("  dropped    0  nothing to drop")
        return out


def parse_dates(series: pd.Series) -> pd.Series:
    """Parse DD/MM/YYYY and YYYY-MM-DD, in that order of preference.

    Meta's Ad Library shows dates day-first, and a hand-filled sheet often
    mixes the two, so try day-first and fill the gaps with ISO.
    """
    text = series.astype("string").str.strip()
    parsed = pd.to_datetime(text, format="%d/%m/%Y", errors="coerce")
    parsed = parsed.fillna(pd.to_datetime(text, format="%Y-%m-%d", errors="coerce"))
    # Only guess at what the two strict formats could not read, so a sheet of
    # ISO dates does not trip the day-first heuristic.
    rest = parsed.isna()
    if rest.any():
        parsed = parsed.fillna(
            pd.to_datetime(text.where(rest), errors="coerce", dayfirst=True)
        )
    return parsed


def load_competitors(path: str | None = None) -> tuple[pd.DataFrame, ImportReport]:
    """Load the real CSV if present, else the simulated set."""
    real_path = path or REAL_CSV
    if os.path.exists(real_path) and os.path.getsize(real_path) > 0:
        df, report = _load_and_clean(real_path, source="real")
        if report.rows_kept > 0:
            return df, report
        print("  real CSV had no usable rows, falling back to the simulated set")
    return _load_and_clean(SIM_CSV, source="simulated")


def _load_and_clean(path: str, source: str) -> tuple[pd.DataFrame, ImportReport]:
    raw = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8")
    report = ImportReport(source=source, rows_read=len(raw))

    missing = [c for c in REQUIRED_COLUMNS if c not in raw.columns]
    if missing:
        raise MissingColumns(
            f"{os.path.basename(path)} is missing required column(s): "
            f"{', '.join(missing)}. Copy the header row from "
            f"data/real/competitor_ads_TEMPLATE.csv."
        )

    df = raw[REQUIRED_COLUMNS].copy()
    for col in TEXT_COLUMNS:
        df[col] = df[col].astype("string").str.strip()

    before = len(df)
    df = df.drop_duplicates()
    report.dropped["exact duplicate rows"] = before - len(df)

    before = len(df)
    df = df[(df.brand.fillna("") != "") & (df.start_date.fillna("") != "")]
    report.dropped["blank brand or start date"] = before - len(df)

    df["start_date"] = parse_dates(df.start_date)
    df["snapshot_date"] = parse_dates(df.snapshot_date)

    before = len(df)
    df = df[df.start_date.notna()]
    report.dropped["unreadable start date"] = before - len(df)

    # A snapshot date is the day the ad was seen. Missing means today's import.
    if df.snapshot_date.isna().any():
        fill = df.snapshot_date.max()
        if pd.isna(fill):
            fill = pd.Timestamp.today().normalize()
        df["snapshot_date"] = df.snapshot_date.fillna(fill)

    before = len(df)
    df = df[df.start_date <= df.snapshot_date]
    report.dropped["start date after snapshot date"] = before - len(df)

    df["discount_pct"] = (
        pd.to_numeric(df.discount_pct, errors="coerce").fillna(0).clip(0, 90).astype(int)
    )

    df = _fill_missing_tags(df, report)

    df["days_live"] = (df.snapshot_date - df.start_date).dt.days.clip(lower=0).astype(int)
    df["is_active"] = (
        df.is_active.astype("string").str.lower().isin(["true", "yes", "1", "y"])
    )

    df["snapshot_date"] = df.snapshot_date.dt.strftime("%Y-%m-%d")
    df["start_date"] = df.start_date.dt.strftime("%Y-%m-%d")

    report.rows_kept = len(df)
    report.brands = int(df.brand.nunique())
    if len(df):
        report.snapshot_date = str(df.snapshot_date.max())
    return df.reset_index(drop=True), report


def _fill_missing_tags(df: pd.DataFrame, report: ImportReport) -> pd.DataFrame:
    """Fill blank or out-of-vocabulary tag cells using the tagger."""
    vocab = {
        "language": tag_creatives.LANGUAGES,
        "hook_type": tag_creatives.HOOK_TYPES,
        "offer_type": tag_creatives.OFFER_TYPES,
        "occasion": tag_creatives.OCCASIONS,
    }
    for col, allowed in vocab.items():
        df[col] = df[col].astype("string").str.strip().str.lower()
        df.loc[~df[col].isin(allowed), col] = pd.NA

    df["format"] = df["format"].astype("string").str.strip().str.lower()
    df.loc[~df["format"].isin(tag_creatives.FORMATS), "format"] = "image"

    need = df[list(vocab)].isna().any(axis=1)
    if not need.any():
        for col in vocab:
            report.tags_filled[col] = 0
        return df

    ads = df.loc[need, ["headline", "primary_text", "format", "ad_library_id"]]
    tags = tag_creatives.tag_ads(
        [
            {
                "headline": r.headline or "",
                "primary_text": r.primary_text or "",
                "format": r["format"],
                "ad_library_id": r.ad_library_id,
            }
            for _, r in ads.iterrows()
        ]
    )
    tag_frame = pd.DataFrame(tags, index=ads.index)
    for col in vocab:
        filled = df.loc[need, col].isna()
        report.tags_filled[col] = int(filled.sum())
        df.loc[need, col] = df.loc[need, col].fillna(tag_frame[col])
    return df


def write_template(path: str | None = None) -> str:
    """Write the header row plus 2 clearly fake example rows."""
    path = path or os.path.join(ROOT, "data", "real", "competitor_ads_TEMPLATE.csv")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    rows = [
        {
            "snapshot_date": "14/12/2026",
            "brand": "EXAMPLE ROW, DELETE ME",
            "page_name": "Example Modest Wear",
            "ad_library_id": "000000000000000",
            "start_date": "02/11/2026",
            "platforms": "facebook,instagram",
            "format": "image",
            "language": "en",
            "hook_type": "offer",
            "offer_type": "free_shipping",
            "discount_pct": "0",
            "occasion": "none",
            "headline": "Free delivery across the UAE",
            "primary_text": "Example copy. Replace this row with a real ad.",
            "landing_domain": "example.invalid",
            "is_active": "true",
        },
        {
            "snapshot_date": "2026-12-14",
            "brand": "SECOND EXAMPLE ROW, DELETE ME",
            "page_name": "Example Abaya House",
            "ad_library_id": "111111111111111",
            "start_date": "2026-11-20",
            "platforms": "instagram",
            "format": "ugc_video",
            "language": "ar",
            "hook_type": "",
            "offer_type": "",
            "discount_pct": "",
            "occasion": "",
            "headline": "باقة رمضان بسعر خاص",
            "primary_text": "Leave tag columns blank and the tagger fills them in.",
            "landing_domain": "example.invalid",
            "is_active": "true",
        },
    ]
    pd.DataFrame(rows, columns=REQUIRED_COLUMNS).to_csv(
        path, index=False, encoding="utf-8"
    )
    return path


if __name__ == "__main__":
    import _console

    _console.setup()
    template = write_template()
    print(f"wrote {os.path.relpath(template, ROOT)}")
    frame, rep = load_competitors()
    for line in rep.lines():
        print(line)
