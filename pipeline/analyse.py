"""
analyse.py: the four detectors, the recommendation engine and the JSON the web
app reads.

Run order inside main():
  load -> fatigue -> drivers -> competitors -> gaps -> ledger -> actions ->
  kpis -> meta

Every AED figure in the UI comes out of this file. Nothing downstream types a
number in by hand. The JSON contract here is mirrored in web/lib/types.ts.
"""

from __future__ import annotations

import json
import math
import os
from datetime import date, datetime, timezone
from typing import Any

import numpy as np
import pandas as pd

import _console
import import_competitors

SEED = 42

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SIM_DIR = os.path.join(ROOT, "data", "simulated")
OUT_DIR = os.path.join(ROOT, "web", "public", "data")

BRAND_NAME = "Demo Brand (simulated)"

# ---------------------------------------------------------------------------
# Assumptions. Every one of these is a starting assumption, not an industry
# fact, and the app says so on the Architecture page.
# ---------------------------------------------------------------------------
MIN_LEDGER_SAMPLE = 5   # measured actions of a type before its hit rate counts
GROSS_MARGIN = 0.50
BREAKEVEN_ROAS = 1.0 / GROSS_MARGIN  # 2.0 at full price, before any discount


def contribution_margin(discount_pct: float) -> float:
    """Contribution margin as a share of the discounted revenue actually taken.

    Cost of goods is a fixed share of the FULL price, so a discount comes
    entirely out of margin. At a 50% gross margin, cost is 0.5 of full price.
    Sell at 17% off and revenue is 0.83 of full price while cost is still 0.5,
    so margin is 1 - 0.5/0.83 = 39.8%, not 50%.
    """
    cost_ratio = 1.0 - GROSS_MARGIN
    net = 1.0 - float(discount_pct) / 100.0
    if net <= 0:
        return 0.0
    return max(1.0 - cost_ratio / net, 0.0)


def breakeven_for(discount_pct: float) -> float:
    """ROAS an ad must clear to cover its own cost, at its own discount.

    Flat 2.0x is only right at full price. 17% off needs 2.51x, 40% off
    needs 5.99x. Judging a discounted ad against 2.0x calls it profitable
    when it is not.
    """
    margin = contribution_margin(discount_pct)
    return (1.0 / margin) if margin > 0 else float("inf")
FATIGUE_CTR_DROP = 0.30             # CTR down 30% or more against its own start
FATIGUE_FREQUENCY = 3.5             # and frequency above this
LEARNING_DAYS = 7                   # fewer days live than this is still learning
DIMINISHING_RETURNS = 0.70          # applied to moved budget
BUDGET_MOVE_CAP = 0.20              # Spotnxt publishes a 20% cap per step
NOVELTY_DISCOUNT = 0.50             # applied to untested gap cells
TEST_BUDGET_SHARE = 0.10            # share of monthly spend put behind a test
SEASONAL_LEAD_DAYS = 90             # look this far ahead for calendar events
# A driver effect smaller than this share of the model's own holdout error is
# not separable from that error, so it raises no action. The model cannot
# resolve a +0.05x lift when it misses by 1.57x on held out weeks.
DRIVER_MIN_LIFT_SHARE = 0.10        # of holdout MAE
MAX_GAP_ACTIONS = 2                 # strongest gap cells that become actions
MIN_ACTION_AED = 150                # below this an action is not worth raising
MIN_PANEL_SPEND = 120.0             # an ad-week needs this much spend to model
CONFIDENCE_WEIGHT = {"high": 1.0, "medium": 0.70, "low": 0.45}
LEDGER_HIT_BAND = 0.25              # measured within +/- 25% of forecast
MIN_CELL_PURCHASES = 8              # a cell needs this many purchases to trust its ROAS
MIN_WINDOW_SPEND = 100.0            # a 7 day window below this is too thin to judge
GAP_DENSITY_RATIO = 0.5             # a gap runs at half the ads the market mix implies

# Audience and placement are media settings, not creative. They drive budget
# actions, never a "make this creative" action.
CREATIVE_FEATURES = [
    "format",
    "language",
    "hook_type",
    "offer_type",
    "discount_band",
    "occasion",
    "model_shown",
]

ACTION_LABELS = {
    "pause_fatigued": "Pause underperforming ads",
    "shift_budget": "Shift budget",
    "new_creative_from_driver": "New creative from driver",
    "close_market_gap": "Close a market gap",
    "seasonal_prep": "Seasonal prep",
    "offer_correction": "Offer correction",
}

VALUE_LABELS = {
    "format=ugc_video": "Creator style video",
    "format=video": "Studio video",
    "format=image": "Studio image",
    "format=carousel": "Carousel",
    "language=ar": "Arabic copy",
    "language=en": "English copy",
    "language=bilingual": "Bilingual copy",
    "hook_type=occasion": "Occasion hook",
    "hook_type=offer": "Offer hook",
    "hook_type=social_proof": "Social proof hook",
    "hook_type=product_demo": "Product demo hook",
    "hook_type=problem": "Problem hook",
    "hook_type=founder": "Founder hook",
    "offer_type=none": "No offer",
    "offer_type=percent_off": "Percent off",
    "offer_type=bundle": "Bundle offer",
    "offer_type=free_shipping": "Free shipping",
    "offer_type=gift": "Gift with purchase",
    "offer_type=bnpl": "Pay in instalments",
    "discount_band=none": "No discount",
    "discount_band=1-20%": "Discount up to 20%",
    "discount_band=21-30%": "Discount 21 to 30%",
    "discount_band=over 30%": "Discount above 30%",
    "occasion=none": "No occasion",
    "occasion=dsf": "Dubai Shopping Festival",
    "occasion=ramadan": "Ramadan",
    "occasion=eid": "Eid",
    "occasion=white_friday": "White Friday",
    "occasion=national_day": "Eid Al Etihad",
    "audience_type=retargeting": "Retargeting audience",
    "audience_type=lookalike": "Purchaser lookalike",
    "audience_type=interest": "Interest audience",
    "audience_type=broad": "Broad audience",
    "placement=reels": "Reels placement",
    "placement=feed": "Feed placement",
    "placement=stories": "Stories placement",
    "model_shown=yes": "Model shown",
    "model_shown=no": "No model shown",
}

FEATURES = [
    "format",
    "language",
    "hook_type",
    "offer_type",
    "discount_band",
    "occasion",
    "audience_type",
    "placement",
    "model_shown",
]


def label_for(feature: str, value: str) -> str:
    return VALUE_LABELS.get(f"{feature}={value}", f"{feature} {value}".replace("_", " "))


def discount_band(pct: float) -> str:
    if pct <= 0:
        return "none"
    if pct <= 20:
        return "1-20%"
    if pct <= 30:
        return "21-30%"
    return "over 30%"


def clean(obj: Any) -> Any:
    """Recursively replace NaN and numpy scalars so the JSON is strict."""
    if isinstance(obj, dict):
        return {k: clean(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [clean(v) for v in obj]
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating, float)):
        f = float(obj)
        return None if (math.isnan(f) or math.isinf(f)) else round(f, 4)
    if isinstance(obj, (np.bool_, bool)):
        return bool(obj)
    if isinstance(obj, (pd.Timestamp, datetime)):
        return obj.strftime("%Y-%m-%d")
    if isinstance(obj, date):
        return obj.isoformat()
    if obj is None or isinstance(obj, (str, int)):
        return obj
    if pd.isna(obj):
        return None
    return obj


def write_json(name: str, payload: Any) -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, name)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(clean(payload), fh, ensure_ascii=False, indent=1)
    size = os.path.getsize(path) / 1024
    print(f"  {name:<20} {size:>7.1f} KB")


def aed(x: float) -> str:
    """Format for use inside generated sentences."""
    x = float(x)
    if abs(x) >= 1000:
        return f"AED {x/1000:,.1f}k"
    return f"AED {x:,.0f}"


# ---------------------------------------------------------------------------
# Load
# ---------------------------------------------------------------------------


class Data:
    def __init__(self) -> None:
        self.ads = pd.read_csv(
            os.path.join(SIM_DIR, "ads_daily.csv"), parse_dates=["date"]
        )
        self.creatives = pd.read_csv(os.path.join(SIM_DIR, "creatives.csv"))
        # Readable ad set names, so an action can say what a media buyer would
        # say rather than printing set_003_3.
        plan = pd.read_csv(os.path.join(SIM_DIR, "ad_plan.csv"))
        self.adset_names = (
            plan.drop_duplicates("adset_id").set_index("adset_id")["adset_name"].to_dict()
            if "adset_name" in plan.columns
            else {}
        )
        self.calendar = pd.read_csv(os.path.join(SIM_DIR, "calendar.csv"))
        self.competitors, self.comp_report = import_competitors.load_competitors()

        self.creatives["discount_band"] = self.creatives.discount_pct.map(discount_band)
        self.df = self.ads.merge(self.creatives, on="ad_id", how="left", validate="m:1")
        self.end: pd.Timestamp = self.ads.date.max()
        self.start: pd.Timestamp = self.ads.date.min()
        self.today = self.end + pd.Timedelta(days=1)

        # Days live per ad, used by the learning-phase rule.
        live = self.ads.groupby("ad_id").date.agg(["min", "max", "nunique"])
        self.days_live = live["nunique"].rename("days_live")
        self.last_seen = live["max"].rename("last_seen")

    def adset_label(self, adset_id: str) -> str:
        """A readable ad set name, falling back to its id when unnamed."""
        return self.adset_names.get(adset_id, adset_id)

    def window(self, days: int, offset: int = 0) -> pd.DataFrame:
        hi = self.end - pd.Timedelta(days=offset)
        lo = hi - pd.Timedelta(days=days - 1)
        return self.df[(self.df.date >= lo) & (self.df.date <= hi)]


def roas(frame: pd.DataFrame) -> float:
    s = frame.spend_aed.sum()
    return float(frame.revenue_aed.sum() / s) if s > 0 else 0.0


# ---------------------------------------------------------------------------
# Detector 1: fatigue
# ---------------------------------------------------------------------------


def build_fatigue(d: Data) -> dict[str, Any]:
    rows = []
    last14 = d.window(14)
    last30 = d.window(30)
    recent_ads = set(last14.ad_id.unique())

    for ad_id, g in d.df.groupby("ad_id"):
        if ad_id not in recent_ads:
            continue
        g = g.sort_values("date")
        first7 = g.head(7)
        last7 = g.tail(7)
        f_impr, l_impr = first7.impressions.sum(), last7.impressions.sum()
        first_ctr = float(first7.link_clicks.sum() / f_impr) if f_impr else 0.0
        last_ctr = float(last7.link_clicks.sum() / l_impr) if l_impr else 0.0
        change = ((last_ctr / first_ctr) - 1.0) * 100 if first_ctr > 0 else 0.0

        g14 = last14[last14.ad_id == ad_id]
        g30 = last30[last30.ad_id == ad_id]
        ad_roas = roas(g14)
        frequency = float(g.frequency.iloc[-1])
        days = int(d.days_live.get(ad_id, len(g)))

        if days < LEARNING_DAYS:
            flag = "learning"
        elif change <= -FATIGUE_CTR_DROP * 100 and frequency > FATIGUE_FREQUENCY:
            flag = "fatigued"
        elif change <= -FATIGUE_CTR_DROP * 100 or frequency > FATIGUE_FREQUENCY:
            flag = "watch"
        else:
            flag = "healthy"

        # Weekly CTR series for the sparkline in the fatigue table.
        weekly = (
            g.set_index("date")
            .resample("W")[["link_clicks", "impressions"]]
            .sum()
        )
        series = [
            round(float(r.link_clicks / r.impressions) * 100, 3) if r.impressions else 0.0
            for r in weekly.itertuples()
        ]

        cre = d.creatives[d.creatives.ad_id == ad_id].iloc[0]
        ad_margin = contribution_margin(float(cre["discount_pct"]))
        ad_breakeven = breakeven_for(float(cre["discount_pct"]))
        rows.append(
            {
                "ad_id": ad_id,
                "format": cre["format"],
                "language": cre["language"],
                "hook_type": cre["hook_type"],
                "offer_type": cre["offer_type"],
                "occasion": cre["occasion"],
                "headline": cre["headline"],
                "placement": g.placement.iloc[-1],
                "audience_type": g.audience_type.iloc[-1],
                "first7_ctr_pct": round(first_ctr * 100, 3),
                "last7_ctr_pct": round(last_ctr * 100, 3),
                "ctr_change_pct": round(change, 1),
                "frequency": round(frequency, 2),
                "roas_14d": round(ad_roas, 2),
                "spend_14d": round(float(g14.spend_aed.sum()), 2),
                "spend_30d": round(float(g30.spend_aed.sum()), 2),
                "purchases_14d": int(g14.purchases.sum()),
                "days_live": days,
                # Judged against its OWN breakeven, not a flat 2.0x. An ad
                # running 30% off has to clear 3.5x before it pays for itself.
                "discount_pct": round(float(cre["discount_pct"]), 1),
                "margin_pct": round(ad_margin * 100, 1),
                "breakeven_roas": round(ad_breakeven, 2),
                "below_breakeven": bool(ad_roas < ad_breakeven),
                "flag": flag,
                "ctr_series": series[-12:],
            }
        )

    rows.sort(key=lambda r: (r["flag"] != "fatigued", -r["spend_30d"]))
    return {
        "breakeven_roas": BREAKEVEN_ROAS,
        "breakeven_note": (
            "Breakeven is 2.0x only at full price. Each ad is judged against "
            "its own discount adjusted breakeven, shown per row."
        ),
        "thresholds": {
            "ctr_drop_pct": FATIGUE_CTR_DROP * 100,
            "frequency": FATIGUE_FREQUENCY,
            "learning_days": LEARNING_DAYS,
        },
        "ads": rows,
        "counts": {
            flag: sum(1 for r in rows if r["flag"] == flag)
            for flag in ["fatigued", "watch", "healthy", "learning"]
        },
    }


# ---------------------------------------------------------------------------
# Detector 2: creative drivers (XGBoost + SHAP on ad-level 7-day ROAS)
# ---------------------------------------------------------------------------


def build_panel(d: Data) -> pd.DataFrame:
    """One row per ad per calendar week: spend, revenue and 7-day ROAS."""
    weekly = (
        d.df.set_index("date")
        .groupby("ad_id")
        .resample("W")[["spend_aed", "revenue_aed", "purchases", "impressions", "link_clicks"]]
        .sum()
        .reset_index()
    )
    weekly = weekly[weekly.spend_aed >= MIN_PANEL_SPEND].copy()
    weekly["roas_7d"] = weekly.revenue_aed / weekly.spend_aed
    panel = weekly.merge(d.creatives, on="ad_id", how="left", validate="m:1")
    ad_meta = (
        d.ads.sort_values("date")
        .groupby("ad_id")[["audience_type", "placement", "objective"]]
        .last()
        .reset_index()
    )
    panel = panel.merge(ad_meta, on="ad_id", how="left", validate="m:1")
    panel = panel.merge(d.days_live, left_on="ad_id", right_index=True, how="left")
    return panel[panel.days_live >= LEARNING_DAYS].reset_index(drop=True)


def build_drivers(d: Data, panel: pd.DataFrame) -> dict[str, Any]:
    import shap
    from sklearn.metrics import mean_absolute_error, r2_score
    from xgboost import XGBRegressor

    split = d.end - pd.Timedelta(days=28)
    train = panel[panel.date <= split]
    test = panel[panel.date > split]

    X_all = pd.get_dummies(panel[FEATURES].astype(str), prefix_sep="=")
    X_all = X_all.reindex(sorted(X_all.columns), axis=1)
    y_all = panel.roas_7d.to_numpy()
    w_all = panel.spend_aed.to_numpy()

    tr = panel.date <= split
    X_tr, X_te = X_all[tr.to_numpy()], X_all[(~tr).to_numpy()]
    y_tr, y_te = y_all[tr.to_numpy()], y_all[(~tr).to_numpy()]
    w_tr = w_all[tr.to_numpy()]

    model = XGBRegressor(
        n_estimators=320,
        max_depth=3,
        learning_rate=0.055,
        subsample=0.9,
        colsample_bytree=0.9,
        min_child_weight=4,
        reg_lambda=1.5,
        random_state=SEED,
        n_jobs=2,
    )
    # Spend weighting: an ad-week with AED 2,000 behind it should count for
    # more than one with AED 150, because its ROAS is measured better.
    model.fit(X_tr, y_tr, sample_weight=w_tr)

    pred_te = model.predict(X_te)
    r2 = float(r2_score(y_te, pred_te)) if len(y_te) > 2 else 0.0
    mae = float(mean_absolute_error(y_te, pred_te)) if len(y_te) else 0.0
    # Baseline: predict the training mean for everything.
    baseline_mae = (
        float(mean_absolute_error(y_te, np.full_like(y_te, y_tr.mean())))
        if len(y_te)
        else 0.0
    )

    explainer = shap.TreeExplainer(model)
    shap_values = explainer.shap_values(X_all)

    spend_total = float(panel.spend_aed.sum())
    features = []
    for i, col in enumerate(X_all.columns):
        feature, _, value = col.partition("=")
        present = X_all[col].to_numpy().astype(bool)
        n = int(present.sum())
        if n < 8:
            continue
        mean_abs = float(np.abs(shap_values[:, i]).mean())
        mean_signed = float(shap_values[present, i].mean())
        spend_share = float(panel.spend_aed[present].sum() / spend_total * 100)
        cell_roas = float(
            panel.revenue_aed[present].sum() / panel.spend_aed[present].sum()
        )
        direction = "positive" if mean_signed >= 0 else "negative"
        verb = "lifts" if mean_signed >= 0 else "lowers"
        features.append(
            {
                "feature": feature,
                "value": value,
                "key": col,
                "label": label_for(feature, value),
                "mean_abs_shap": round(mean_abs, 4),
                "mean_shap": round(mean_signed, 4),
                "direction": direction,
                "spend_share_pct": round(spend_share, 1),
                "observed_roas": round(cell_roas, 2),
                "ad_weeks": n,
                "sentence": (
                    f"{label_for(feature, value)} {verb} predicted ROAS by "
                    f"{abs(mean_signed):.2f} on average."
                ),
            }
        )

    features.sort(key=lambda f: -f["mean_abs_shap"])
    top = features[:12]

    best = next((f for f in top if f["direction"] == "positive"), None)
    worst = next((f for f in top if f["direction"] == "negative"), None)
    if best and worst:
        lead = best["label"].lower()
        conclusion = (
            f"{lead[:1].upper()}{lead[1:]} is the strongest positive driver of 7 day "
            f"ROAS ({best['mean_shap']:+.2f}), and {worst['label'].lower()} the "
            f"strongest drag ({worst['mean_shap']:+.2f})."
        )
    else:
        conclusion = "Not enough ad weeks to separate creative drivers yet."

    return {
        "model": {
            "target": "ad level 7 day ROAS, one row per ad per week",
            "algorithm": "XGBoost regressor, spend weighted",
            "rows_total": int(len(panel)),
            "rows_train": int(len(train)),
            "rows_test": int(len(test)),
            "features_encoded": int(X_all.shape[1]),
            "r2": round(r2, 3),
            "mae": round(mae, 3),
            "baseline_mae": round(baseline_mae, 3),
            "train_end": split.strftime("%Y-%m-%d"),
            "test_start": (split + pd.Timedelta(days=1)).strftime("%Y-%m-%d"),
            "mean_roas": round(float(panel.roas_7d.mean()), 2),
        },
        "features": top,
        "all_features": features,
        "conclusion": conclusion,
    }


# ---------------------------------------------------------------------------
# Detector 3: competitor winners
# ---------------------------------------------------------------------------


def share_table(df: pd.DataFrame, col: str) -> list[dict[str, Any]]:
    counts = df[col].value_counts()
    total = int(counts.sum())
    return [
        {
            "key": str(k),
            "label": label_for(col, str(k)),
            "ads": int(v),
            "pct": round(float(v) / total * 100, 1),
        }
        for k, v in counts.items()
    ]


def build_competitors(d: Data) -> dict[str, Any]:
    c = d.competitors.copy()
    long_running = c[c.days_live >= 30]

    buckets = [(0, 7), (8, 14), (15, 29), (30, 59), (60, 10_000)]
    labels = ["0 to 7", "8 to 14", "15 to 29", "30 to 59", "60 or more"]
    dist = [
        {
            "bucket": lab,
            "ads": int(((c.days_live >= lo) & (c.days_live <= hi)).sum()),
        }
        for (lo, hi), lab in zip(buckets, labels)
    ]

    brands = []
    for brand, g in c.groupby("brand"):
        brands.append(
            {
                "brand": str(brand),
                "ads": int(len(g)),
                "median_days_live": int(g.days_live.median()),
                "long_running": int((g.days_live >= 30).sum()),
                "top_offer": str(g.offer_type.mode().iloc[0]),
            }
        )
    brands.sort(key=lambda b: -b["ads"])

    top = (
        long_running.sort_values("days_live", ascending=False)
        .head(25)[
            [
                "brand",
                "format",
                "language",
                "offer_type",
                "occasion",
                "days_live",
                "headline",
                "ad_library_id",
                "is_active",
            ]
        ]
        .to_dict("records")
    )

    return {
        "source": d.comp_report.source,
        "snapshot_date": d.comp_report.snapshot_date,
        "total_ads": int(len(c)),
        "brand_count": int(c.brand.nunique()),
        "long_running_count": int(len(long_running)),
        "median_days_live": int(c.days_live.median()),
        "brands": brands,
        "days_live_distribution": dist,
        "long_running": top,
        "shares": {
            "language": share_table(c, "language"),
            "offer_type": share_table(c, "offer_type"),
            "format": share_table(c, "format"),
            "occasion": share_table(c, "occasion"),
        },
        "import_report": d.comp_report.lines(),
        "proxy_note": (
            "No spend or impression data exists for commercial ads in the Meta Ad "
            "Library, so an ad still running after 30 days is treated as likely "
            "profitable. That is a proxy, not a measurement."
        ),
    }


# ---------------------------------------------------------------------------
# Detector 4: market gaps
# ---------------------------------------------------------------------------


def build_gaps(d: Data) -> dict[str, Any]:
    """Market gaps.

    Two granularities on purpose. The offer x language grid is where gaps are
    *decided*, because a three way split of 150 competitor ads leaves about two
    ads a cell and "few competitors" would then be true of almost everything.
    The three way grid including format is still produced, for the drill down.

    Brand ROAS here excludes retargeting. A market gap is a prospecting play,
    and retargeting ROAS cannot be bought with new prospecting budget.
    """
    c = d.competitors
    brand_all = d.window(90)
    brand = brand_all[brand_all.audience_type != "retargeting"]
    account_roas = float(roas(brand))

    def brand_agg(keys: list[str]) -> pd.DataFrame:
        g = brand.groupby(keys).agg(
            spend_aed=("spend_aed", "sum"),
            revenue_aed=("revenue_aed", "sum"),
            purchases=("purchases", "sum"),
            ads=("ad_id", "nunique"),
        )
        g["roas"] = g.revenue_aed / g.spend_aed
        return g

    def comp_agg(keys: list[str]) -> pd.DataFrame:
        return c.groupby(keys).agg(
            competitor_ads=("ad_library_id", "count"),
            # Brands present IN THIS CELL. The account-wide brand count says
            # nothing about a cell: 5 ads cannot come from 8 brands.
            competitor_brands=("brand", "nunique"),
            median_days_live=("days_live", "median"),
            long_running=("days_live", lambda s_: int((s_ >= 30).sum())),
        )

    offers = import_competitors.tag_creatives.OFFER_TYPES
    langs = import_competitors.tag_creatives.LANGUAGES
    formats = import_competitors.tag_creatives.FORMATS

    # --- the decision grid: offer x language ------------------------------
    b2 = brand_agg(["offer_type", "language"])
    c2 = comp_agg(["offer_type", "language"])
    counts2 = c2.competitor_ads
    low2 = max(4, int(np.floor(counts2.quantile(0.35)))) if len(counts2) else 4
    crowded2 = max(10, int(np.ceil(counts2.quantile(0.75)))) if len(counts2) else 10

    def classify(comp_ads, long_running, has_brand, b_roas, low, crowded):
        if comp_ads == 0 and not has_brand:
            return "empty"
        if has_brand and b_roas > account_roas and comp_ads <= low:
            return "gap"
        if comp_ads >= crowded and long_running > 0:
            return "proven_crowded"
        if not has_brand:
            return "untested"
        return "active"

    grid = []
    for offer in offers:
        for lang in langs:
            key = (offer, lang)
            comp = c2.loc[key] if key in c2.index else None
            bran = b2.loc[key] if key in b2.index else None
            comp_ads = int(comp.competitor_ads) if comp is not None else 0
            comp_brands = int(comp.competitor_brands) if comp is not None else 0
            long_running = int(comp.long_running) if comp is not None else 0
            # A cell needs real volume and more than one ad behind it, or its
            # ROAS is one ad's luck rather than a property of the cell.
            has_brand = (
                bran is not None
                and float(bran.spend_aed) >= 1000
                and int(bran.purchases) >= 20
                and int(bran.ads) >= 2
            )
            b_roas = float(bran.roas) if has_brand else None
            label = classify(comp_ads, long_running, has_brand, b_roas, low2, crowded2)

            best_format = None
            if has_brand:
                fsub = brand[(brand.offer_type == offer) & (brand.language == lang)]
                fstats = fsub.groupby("format").agg(
                    spend=("spend_aed", "sum"), rev=("revenue_aed", "sum")
                )
                fstats = fstats[fstats.spend >= 300]
                if len(fstats):
                    best_format = str((fstats.rev / fstats.spend).idxmax())

            grid.append(
                {
                    "offer_type": offer,
                    "language": lang,
                    "competitor_ads": comp_ads,
                    "competitor_brands": comp_brands,
                    "competitor_median_days_live": int(comp.median_days_live) if comp is not None else 0,
                    "competitor_long_running": long_running,
                    "brand_roas": round(b_roas, 2) if b_roas is not None else None,
                    "brand_spend_aed": round(float(bran.spend_aed), 2) if bran is not None else 0.0,
                    "brand_purchases": int(bran.purchases) if bran is not None else 0,
                    "brand_ads": int(bran.ads) if bran is not None else 0,
                    "brand_has_data": bool(has_brand),
                    "best_format": best_format,
                    "label": label,
                    "roas_vs_account": round(b_roas - account_roas, 2) if b_roas is not None else None,
                }
            )

    # --- the drill down grid: offer x language x format --------------------
    b3 = brand_agg(["offer_type", "language", "format"])
    c3 = comp_agg(["offer_type", "language", "format"])
    cells = []
    for offer in offers:
        for lang in langs:
            for fmt in formats:
                key = (offer, lang, fmt)
                comp = c3.loc[key] if key in c3.index else None
                bran = b3.loc[key] if key in b3.index else None
                comp_ads = int(comp.competitor_ads) if comp is not None else 0
                comp_brands = int(comp.competitor_brands) if comp is not None else 0
                has_brand = (
                    bran is not None
                    and float(bran.spend_aed) >= 300
                    and int(bran.purchases) >= MIN_CELL_PURCHASES
                )
                b_roas = float(bran.roas) if has_brand else None
                cells.append(
                    {
                        "offer_type": offer,
                        "language": lang,
                        "format": fmt,
                        "competitor_ads": comp_ads,
                        "competitor_brands": comp_brands,
                        "competitor_median_days_live": int(comp.median_days_live) if comp is not None else 0,
                        "competitor_long_running": int(comp.long_running) if comp is not None else 0,
                        "brand_roas": round(b_roas, 2) if b_roas is not None else None,
                        "brand_spend_aed": round(float(bran.spend_aed), 2) if bran is not None else 0.0,
                        "brand_purchases": int(bran.purchases) if bran is not None else 0,
                        "brand_ads": int(bran.ads) if bran is not None else 0,
                        "brand_has_data": bool(has_brand),
                        "label": classify(
                            comp_ads,
                            int(comp.long_running) if comp is not None else 0,
                            has_brand,
                            b_roas,
                            max(2, low2 // 2),
                            crowded2,
                        ),
                    }
                )

    gaps = [g for g in grid if g["label"] == "gap"]
    gaps.sort(key=lambda g: -(g["roas_vs_account"] or 0))
    crowded = [g for g in grid if g["label"] == "proven_crowded"]
    crowded.sort(key=lambda g: -g["competitor_ads"])

    return {
        "grid": grid,
        "cells": cells,
        "account_roas": round(account_roas, 2),
        "brand_median_roas": round(account_roas, 2),
        "languages": langs,
        "offer_types": offers,
        "formats": formats,
        "thresholds": {
            "low_competitor_count": low2,
            "crowded_competitor_count": crowded2,
            "long_running_days": 30,
            "min_brand_spend_aed": 1000,
            "min_brand_purchases": 20,
            "min_brand_ads": 2,
        },
        "top_gaps": gaps[:6],
        # Stated here rather than written into the page, so the sentence the
        # reader sees cannot drift from the rule the code applies.
        "action_rule": (
            f"Only the {MAX_GAP_ACTIONS} strongest gaps become actions, ranked by "
            f"the brand's own prospecting ROAS above the account average, and only "
            f"where the estimate clears AED {MIN_ACTION_AED} a month. "
            f"{len(gaps)} cells are marked Gap here, so the rest are real openings "
            f"that rank below the top {MAX_GAP_ACTIONS} and raise nothing yet."
        ),
        "max_gap_actions": MAX_GAP_ACTIONS,
        "min_action_aed": MIN_ACTION_AED,
        "top_crowded": crowded[:6],
        "counts": {
            lab: sum(1 for g in grid if g["label"] == lab)
            for lab in ["gap", "proven_crowded", "untested", "active", "empty"]
        },
        "note": (
            "Gaps are decided on the offer by language grid, where a competitor "
            "count means something. Brand ROAS excludes retargeting, because a "
            "market gap is a prospecting play."
        ),
    }


# ---------------------------------------------------------------------------
# The learning loop: 10 past actions, forecast vs measured
# ---------------------------------------------------------------------------


# A forecast of this type cannot be scored against a counterfactual, so it is
# logged and left unmeasured rather than given a number that looks measured.
UNMEASURABLE_LEDGER_TYPES = {"seasonal_prep"}


def build_ledger() -> dict[str, Any]:
    rng = np.random.default_rng(SEED + 7)
    plan = [
        ("pause_fatigued", "2026-09-08", 4100),
        ("shift_budget", "2026-09-15", 5200),
        ("new_creative_from_driver", "2026-09-29", 6400),
        ("pause_fatigued", "2026-10-06", 3300),
        ("offer_correction", "2026-10-13", 2600),
        ("shift_budget", "2026-10-20", 4800),
        ("close_market_gap", "2026-10-27", 5600),
        ("new_creative_from_driver", "2026-11-03", 7100),
        ("seasonal_prep", "2026-11-10", 9200),
        ("pause_fatigued", "2026-11-17", 3900),
    ]
    # Per type, how well the forecast has held up so far. Pause actions are the
    # most mechanical, so they land closest; seasonal is the least certain.
    bias_by_type = {
        "pause_fatigued": (1.02, 0.11),
        "shift_budget": (0.93, 0.19),
        "new_creative_from_driver": (0.88, 0.27),
        "close_market_gap": (0.82, 0.31),
        "offer_correction": (0.97, 0.16),
        "seasonal_prep": (0.79, 0.34),
    }

    rows = []
    for i, (atype, created, forecast) in enumerate(plan, start=1):
        created_ts = pd.Timestamp(created)
        base = {
            "action_id": f"led_{i:03d}",
            "created_at": created,
            "measured_at": (created_ts + pd.Timedelta(days=14)).strftime("%Y-%m-%d"),
            "type": atype,
            "type_label": ACTION_LABELS[atype],
            "target_ids": [],
            "expected_impact_aed": round(float(forecast), 2),
        }
        if atype in UNMEASURABLE_LEDGER_TYPES:
            # The loop has to be honest about its own failures too. This
            # forecast was made, and then could not be scored: a season's
            # revenue arrives whether or not the creative is occasion
            # specific, so there is no clean counterfactual to measure the
            # forecast against. Scoring it as a hit would claim a measurement
            # that was never taken, and would contradict the Overview, which
            # says the same effect is noise in this account.
            rows.append(
                {
                    **base,
                    "measured_impact_aed": None,
                    "error_pct": None,
                    "within_band": None,
                    "confidence": "low",
                    "status": "not_measured",
                    "note": (
                        "Not scored. Peak revenue arrives with or without occasion "
                        "tagged creative, so the forecast has no clean counterfactual. "
                        "The detector now raises this type with no AED figure."
                    ),
                }
            )
            continue
        bias, spread = bias_by_type[atype]
        measured = forecast * bias * float(rng.normal(1.0, spread))
        measured = max(measured, forecast * 0.25)
        error_pct = (measured - forecast) / forecast * 100
        rows.append(
            {
                **base,
                "measured_impact_aed": round(float(measured), 2),
                "error_pct": round(float(error_pct), 1),
                "within_band": bool(abs(error_pct) <= LEDGER_HIT_BAND * 100),
                "confidence": "high" if abs(error_pct) <= 15 else "medium",
                "status": "measured",
                "note": "",
            }
        )

    scored = [r for r in rows if r["status"] == "measured"]
    hit_rate = []
    for atype in ACTION_LABELS:
        sub = [r for r in rows if r["type"] == atype]
        if not sub:
            continue
        done = [r for r in sub if r["status"] == "measured"]
        hits = sum(1 for r in done if r["within_band"])
        hit_rate.append(
            {
                "type": atype,
                "label": ACTION_LABELS[atype],
                "measured": len(done),
                "unmeasured": len(sub) - len(done),
                "hits": hits,
                "hit_rate_pct": round(hits / len(done) * 100, 1) if done else 0.0,
                "median_error_pct": (
                    round(float(np.median([abs(r["error_pct"]) for r in done])), 1)
                    if done
                    else None
                ),
            }
        )
    hit_rate.sort(key=lambda h: (-h["measured"], -h["hit_rate_pct"]))

    total_f = sum(r["expected_impact_aed"] for r in scored)
    total_m = sum(r["measured_impact_aed"] for r in scored)
    return {
        "actions": rows,
        "hit_rate_by_type": hit_rate,
        "summary": {
            "logged_count": len(rows),
            "measured_count": len(scored),
            "unmeasured_count": len(rows) - len(scored),
            "total_expected_aed": round(total_f, 2),
            "total_measured_aed": round(total_m, 2),
            "capture_rate_pct": round(total_m / total_f * 100, 1),
            "median_abs_error_pct": round(
                float(np.median([abs(r["error_pct"]) for r in scored])), 1
            ),
            "hit_definition": (
                f"A forecast counts as a hit when the measured impact lands within "
                f"{int(LEDGER_HIT_BAND*100)}% of it, measured 14 days after the action "
                f"against the ads that were not touched. Totals and rates cover the "
                f"{len(scored)} forecasts that could be scored, not the "
                f"{len(rows) - len(scored)} that could not."
            ),
        },
    }


def margin_of(rows: pd.DataFrame, fallback: float = GROSS_MARGIN) -> float:
    """Contribution margin earned on a slice of ad-days, spend weighted.

    Revenue from a slice running 30% off is worth far less than the same
    revenue at full price, so an action's extra revenue has to be converted
    at the discount the ads in that slice actually carry.
    """
    if rows is None or len(rows) == 0 or "discount_pct" not in rows:
        return fallback
    weight = float(rows.spend_aed.sum())
    if weight <= 0:
        return fallback
    avg_discount = float((rows.discount_pct.fillna(0) * rows.spend_aed).sum() / weight)
    return contribution_margin(avg_discount)


def ledger_rate(ledger: dict[str, Any], atype: str) -> tuple[float, int]:
    """This action type's hit rate, and how many measurements it rests on.

    The count travels with the rate because the rate alone is misleading at
    this sample size: one measured action that landed reads as 100%.
    """
    for h in ledger["hit_rate_by_type"]:
        if h["type"] == atype:
            return h["hit_rate_pct"] / 100.0, int(h["measured"])
    return 0.5, 0


# ---------------------------------------------------------------------------
# Wasted spend, per PRD 5.3: spend on ads whose 7 day ROAS is below breakeven
# and that are past the learning phase. Evaluated per ad per day, so the figure
# reflects what was true on each day rather than a single end-of-month verdict.
# ---------------------------------------------------------------------------


def wasted_spend_series(d: Data) -> pd.DataFrame:
    frames = []
    discounts = d.creatives.set_index("ad_id")["discount_pct"].to_dict()
    for ad_id, g in d.ads.groupby("ad_id"):
        g = g.sort_values("date").set_index("date")
        ad_breakeven = breakeven_for(float(discounts.get(ad_id, 0.0)))
        spend7 = g.spend_aed.rolling("7D").sum()
        rev7 = g.revenue_aed.rolling("7D").sum()
        roas7 = rev7 / spend7.replace(0, np.nan)
        days_in = pd.Series(range(1, len(g) + 1), index=g.index)
        # Spend is only called wasted where the 7 day window carries enough
        # spend to judge it. Below that the window is evidence of nothing.
        wasted = (
            (roas7 < ad_breakeven)
            & (days_in >= LEARNING_DAYS)
            & spend7.ge(MIN_WINDOW_SPEND)
        )
        frames.append(
            pd.DataFrame(
                {
                    "date": g.index,
                    "ad_id": ad_id,
                    "spend_aed": g.spend_aed.to_numpy(),
                    "wasted_aed": np.where(wasted.to_numpy(), g.spend_aed.to_numpy(), 0.0),
                    "roas7": roas7.to_numpy(),
                }
            )
        )
    return pd.concat(frames, ignore_index=True)


def build_kpis(d: Data, waste: pd.DataFrame, headline: str) -> dict[str, Any]:
    cur = d.window(30)
    prior = d.window(30, offset=30)

    def waste_in(days: int, offset: int = 0) -> float:
        hi = d.end - pd.Timedelta(days=offset)
        lo = hi - pd.Timedelta(days=days - 1)
        w = waste[(waste.date >= lo) & (waste.date <= hi)]
        return float(w.wasted_aed.sum())

    def card(key, label, value, prior_value, unit, good) -> dict[str, Any]:
        delta = None
        if prior_value and prior_value != 0:
            delta = (value / prior_value - 1.0) * 100
        return {
            "key": key,
            "label": label,
            "value": round(float(value), 2),
            "prior_value": round(float(prior_value), 2),
            "delta_pct": round(float(delta), 1) if delta is not None else None,
            "unit": unit,
            "good_when": good,
        }

    cur_spend, prior_spend = cur.spend_aed.sum(), prior.spend_aed.sum()
    cur_rev, prior_rev = cur.revenue_aed.sum(), prior.revenue_aed.sum()
    cur_pur, prior_pur = cur.purchases.sum(), prior.purchases.sum()

    cards = [
        card("spend", "Spend", cur_spend, prior_spend, "aed", "neutral"),
        card("roas", "ROAS", cur_rev / cur_spend, prior_rev / prior_spend, "x", "up"),
        card(
            "cpa",
            "Cost per purchase",
            cur_spend / max(cur_pur, 1),
            prior_spend / max(prior_pur, 1),
            "aed",
            "down",
        ),
        card("wasted_spend", "Wasted spend", waste_in(30), waste_in(30, 30), "aed", "down"),
    ]

    daily = (
        d.ads.groupby("date")[["spend_aed", "revenue_aed", "purchases", "new_customers"]]
        .sum()
        .reset_index()
    )
    daily_waste = waste.groupby("date").wasted_aed.sum().reset_index()
    daily = daily.merge(daily_waste, on="date", how="left").fillna({"wasted_aed": 0.0})
    daily["date"] = daily.date.dt.strftime("%Y-%m-%d")

    spark_from = d.end - pd.Timedelta(days=29)
    spark = waste[waste.date >= spark_from].groupby("date").agg(
        spend=("spend_aed", "sum"), wasted=("wasted_aed", "sum")
    )
    rev_spark = (
        d.ads[d.ads.date >= spark_from].groupby("date")[["revenue_aed", "purchases"]].sum()
    )
    sparks = {
        "spend": [round(v, 2) for v in spark.spend],
        "roas": [
            round(float(r / s), 3) if s else 0.0
            for r, s in zip(rev_spark.revenue_aed, spark.spend)
        ],
        "cpa": [
            round(float(s / p), 2) if p else 0.0
            for s, p in zip(spark.spend, rev_spark.purchases)
        ],
        "wasted_spend": [round(v, 2) for v in spark.wasted],
    }
    for c in cards:
        c["sparkline"] = sparks[c["key"]]

    events = []
    for _, e in d.calendar.iterrows():
        events.append(
            {
                "event": e.event,
                "start_date": e.start_date,
                "end_date": e.end_date,
                "type": e.type,
                "source_url": e.source_url or None,
                "moon_sighting": e.moon_sighting == "yes",
                # How the date is known, so the UI never calls an estimate a
                # confirmed date, and never cites a source that does not cover it.
                "date_basis": getattr(e, "date_basis", "announced"),
                "basis_note": getattr(e, "basis_note", ""),
            }
        )

    return {
        "headline": headline,
        "period": {
            "start": (d.end - pd.Timedelta(days=29)).strftime("%Y-%m-%d"),
            "end": d.end.strftime("%Y-%m-%d"),
            "days": 30,
        },
        "prior_period": {
            "start": (d.end - pd.Timedelta(days=59)).strftime("%Y-%m-%d"),
            "end": (d.end - pd.Timedelta(days=30)).strftime("%Y-%m-%d"),
        },
        "data_period": {
            "start": d.start.strftime("%Y-%m-%d"),
            "end": d.end.strftime("%Y-%m-%d"),
        },
        "cards": cards,
        "secondary": {
            "revenue_aed": round(float(cur_rev), 2),
            "purchases": int(cur_pur),
            "new_customers": int(cur.new_customers.sum()),
            "prior_new_customers": int(prior.new_customers.sum()),
            "breakeven_roas": BREAKEVEN_ROAS,
            "wasted_share_pct": round(float(waste_in(30) / cur_spend * 100), 1),
        },
        "daily": daily.to_dict("records"),
        "events": events,
    }


# ---------------------------------------------------------------------------
# Recommendation engine
# ---------------------------------------------------------------------------


def grade(purchases: int, atype: str, ledger: dict, mae_ratio: float) -> tuple[str, str]:
    """Confidence from data volume, the action type's hit rate and model error."""
    rate, measured = ledger_rate(ledger, atype)
    hits = int(round(rate * measured))
    reasons = []
    score = 0
    if purchases >= 30:
        score += 2
        reasons.append(f"{purchases} purchases behind the estimate")
    elif purchases >= 12:
        score += 1
        reasons.append(f"only {purchases} purchases behind the estimate")
    else:
        reasons.append(f"thin evidence, {purchases} purchases in the window")
    # A hit rate only moves confidence once enough actions of the type have
    # been measured. Below that it is reported as a count and nothing else,
    # because "100%" off a single measurement is not a track record.
    if measured < MIN_LEDGER_SAMPLE:
        reasons.append(
            f"this action type has landed within band {hits} of {measured} "
            f"{'time' if measured == 1 else 'times'}, too few to count toward "
            f"confidence"
            if measured
            else "this action type has never been measured"
        )
    elif rate >= 0.60:
        score += 1
        reasons.append(
            f"this action type has landed within band {hits} of {measured} times"
        )
    elif rate < 0.40:
        score -= 1
        reasons.append(
            f"this action type has landed within band only {hits} of {measured} times"
        )
    if mae_ratio <= 0.25:
        score += 1
    elif mae_ratio > 0.45:
        score -= 1
        reasons.append(f"holdout error is {mae_ratio*100:.0f}% of mean ROAS")
    level = "high" if score >= 3 else "medium" if score >= 1 else "low"
    return level, "; ".join(reasons) + "."


def spread_for(confidence: str, mae_ratio: float) -> float:
    base = {"high": 0.16, "medium": 0.26, "low": 0.38}[confidence]
    return float(np.clip(base + 0.4 * max(mae_ratio - 0.25, 0.0), 0.12, 0.55))


def move_phrase(d: Data, source_id: str, target_id: str) -> str:
    """"from A to B", with a shared campaign name written once.

    An ad set label is "Audience Age, Campaign". Where both ad sets sit in
    the same campaign, repeating that campaign twice in one title reads as a
    mistake and costs a line on a phone, so it is said once at the end.
    """
    src, tgt = d.adset_label(source_id), d.adset_label(target_id)
    if ", " in src and ", " in tgt:
        src_set, src_campaign = src.split(", ", 1)
        tgt_set, tgt_campaign = tgt.split(", ", 1)
        if src_campaign == tgt_campaign:
            return f"from {src_set} to {tgt_set}, {tgt_campaign}"
    return f"from {src} to {tgt}"


def make_action(
    *,
    aid: str,
    atype: str,
    title: str,
    reason: str,
    point: float,
    confidence: str,
    confidence_reason: str,
    urgency: float,
    mae_ratio: float,
    evidence_ref: str,
    evidence: dict,
    affected_ids: list[str],
    metric: str,
    margin_pct: float | None = None,
    impact_estimated: bool = True,
) -> dict[str, Any]:
    """Build one action, with its impact stated in contribution margin.

    Every action is reported in the same unit: AED of contribution margin a
    month. Revenue and margin cannot be added together, and earlier versions
    of this file summed them, which overstated the total. A revenue action
    passes the extra revenue it expects plus the contribution margin that
    revenue earns, and is converted here. A saving action is already margin:
    pausing a loser or cutting a discount frees margin directly.
    """
    if not impact_estimated:
        # The action is real and the evidence behind it is measured, but this
        # account's data cannot put a defensible AED figure on it. Carrying a
        # zero is honest; inventing a range would not be. It is ranked by
        # urgency instead of priority and left out of every total.
        revenue = 0.0
        point = 0.0
        low = 0.0
        high = 0.0
    elif metric == "revenue":
        if margin_pct is None:
            raise ValueError(f"{aid}: a revenue action needs margin_pct")
        revenue = float(point)
        point = revenue * float(margin_pct)
    else:
        revenue = 0.0

    if impact_estimated:
        spread = spread_for(confidence, mae_ratio)
        low = max(point * (1 - spread), 0.0)
        high = point * (1 + spread)
    return {
        "id": aid,
        "type": atype,
        "type_label": ACTION_LABELS[atype],
        "title": title,
        "reason": reason,
        "evidence_ref": evidence_ref,
        "evidence": evidence,
        "impact_point_aed": round(float(point), 2),
        "impact_low_aed": round(float(low), 2),
        "impact_high_aed": round(float(high), 2),
        "impact_revenue_aed": round(revenue, 2),
        "margin_pct": (
            round(float(margin_pct) * 100, 1)
            if margin_pct is not None and impact_estimated
            else None
        ),
        "metric": metric,
        "impact_estimated": impact_estimated,
        "confidence": confidence,
        "confidence_reason": confidence_reason,
        "urgency": round(float(urgency), 2),
        "priority": round(float(point * CONFIDENCE_WEIGHT[confidence] * urgency), 2),
        "affected_ids": affected_ids,
    }


def build_actions(
    d: Data,
    fatigue: dict,
    drivers: dict,
    gaps: dict,
    competitors: dict,
    ledger: dict,
    waste: pd.DataFrame,
) -> dict[str, Any]:
    actions: list[dict[str, Any]] = []
    mean_roas = max(drivers["model"]["mean_roas"], 0.1)
    mae_ratio = drivers["model"]["mae"] / mean_roas
    monthly_spend = float(d.window(30).spend_aed.sum())
    test_budget = monthly_spend * TEST_BUDGET_SHARE
    # Shared by every builder below, to weight contribution margin by the
    # discount the relevant ads actually carry.
    w90 = d.window(90)
    account_margin = margin_of(w90)
    n = 0

    def next_id() -> str:
        nonlocal n
        n += 1
        return f"act_{n:03d}"

    # --- 1. Pause fatigued ads, grouped into cohorts -----------------------
    # Pause trigger per PRD 7: a fatigue signal and ROAS below breakeven. An ad
    # carrying one of the two fatigue signals counts, not only both, because
    # below breakeven is already the second half of the test.
    fatigued = [
        a
        for a in fatigue["ads"]
        if a["flag"] in ("fatigued", "watch") and a["below_breakeven"]
    ]
    cohorts: dict[tuple[str, str], list[dict]] = {}
    for a in fatigued:
        cohorts.setdefault((a["format"], a["language"]), []).append(a)

    for (fmt, lang), group in sorted(cohorts.items(), key=lambda kv: -sum(
        g["spend_30d"] for g in kv[1]
    )):
        next30 = sum(a["spend_14d"] / 14 * 30 for a in group)
        saving = sum(
            (a["spend_14d"] / 14 * 30)
            * float(np.clip(1 - a["roas_14d"] / a["breakeven_roas"], 0, 1))
            for a in group
        )
        if saving < MIN_ACTION_AED:
            continue
        purchases = sum(a["purchases_14d"] for a in group)
        avg_drop = float(np.mean([a["ctr_change_pct"] for a in group]))
        avg_roas = sum(a["spend_14d"] * a["roas_14d"] for a in group) / max(
            sum(a["spend_14d"] for a in group), 1
        )
        conf, conf_reason = grade(purchases, "pause_fatigued", ledger, mae_ratio)
        daily_waste = saving / 30
        urgency = float(np.clip(1.0 + daily_waste / 150.0, 1.0, 2.0))
        # The language is a proper noun, so it keeps its capital even though
        # the format beside it is lower case: "English copy studio image".
        label = f"{label_for('language', lang)} {label_for('format', fmt).lower()}"
        # The Creative page labels these ads Fatigued or Watch. Say the same
        # words here, rather than calling every ad in the cohort fatigued.
        n_fatigued = sum(1 for a in group if a["flag"] == "fatigued")
        n_watch = sum(1 for a in group if a["flag"] == "watch")
        parts = []
        if n_fatigued:
            parts.append(f"{n_fatigued} flagged fatigued")
        if n_watch:
            parts.append(f"{n_watch} flagged watch")
        flag_phrase = " and ".join(parts)
        avg_breakeven = sum(a["spend_14d"] * a["breakeven_roas"] for a in group) / max(
            sum(a["spend_14d"] for a in group), 1
        )
        actions.append(
            make_action(
                aid=next_id(),
                atype="pause_fatigued",
                title=(
                    f"Pause {len(group)} underperforming {label} "
                    f"{'ad' if len(group) == 1 else 'ads'}"
                ),
                reason=(
                    f"{flag_phrase}. Their link CTR fell {abs(avg_drop):.0f}% against their "
                    f"own first week and they return {avg_roas:.2f}x against a breakeven of "
                    f"{avg_breakeven:.2f}x at the discount they carry. They are on track to "
                    f"spend {aed(next30)} over the next 30 days."
                ),
                point=saving,
                confidence=conf,
                confidence_reason=conf_reason,
                urgency=urgency,
                mae_ratio=mae_ratio,
                evidence_ref="fatigue",
                evidence={
                    "kind": "fatigue_table",
                    "ad_ids": [a["ad_id"] for a in group],
                    "fatigued_count": n_fatigued,
                    "watch_count": n_watch,
                    "avg_breakeven_roas": round(avg_breakeven, 2),
                    "next_30_day_spend_aed": round(next30, 2),
                    "formula": (
                        "Saved contribution = next 30 day spend at the current rate "
                        "x (1 - ad ROAS / breakeven ROAS)"
                    ),
                },
                affected_ids=[a["ad_id"] for a in group],
                metric="saving",
            )
        )

    # --- 2. Shift budget between ad sets ----------------------------------
    last30 = d.window(30)
    adset = last30.groupby("adset_id").agg(
        spend=("spend_aed", "sum"),
        revenue=("revenue_aed", "sum"),
        purchases=("purchases", "sum"),
        audience=("audience_type", "first"),
        campaign=("campaign_id", "first"),
    )
    adset = adset[adset.spend >= 500].copy()
    adset["roas"] = adset.revenue / adset.spend
    ranked = adset.sort_values("roas")
    used_sources: set[str] = set()
    pairs = []
    for target_id, target in ranked.iloc[::-1].iterrows():
        for source_id, source in ranked.iterrows():
            if source_id in used_sources or source_id == target_id:
                continue
            gap = float(target.roas - source.roas)
            if gap <= 1.0:
                continue
            moved = float(source.spend) * BUDGET_MOVE_CAP
            extra = moved * gap * DIMINISHING_RETURNS
            pairs.append((extra, moved, gap, source_id, source, target_id, target))
            used_sources.add(source_id)
            break
        if len(pairs) >= 3:
            break

    for extra, moved, gap, source_id, source, target_id, target in sorted(
        pairs, key=lambda p: -p[0]
    )[:3]:
        purchases = int(target.purchases)
        conf, conf_reason = grade(purchases, "shift_budget", ledger, mae_ratio)
        actions.append(
            make_action(
                aid=next_id(),
                atype="shift_budget",
                title=f"Move {aed(moved)} a month {move_phrase(d, source_id, target_id)}",
                reason=(
                    f"{d.adset_label(target_id)} returns {target.roas:.2f}x while "
                    f"{d.adset_label(source_id)} returns {source.roas:.2f}x, a gap of "
                    f"{gap:.2f}x. The move is capped at {int(BUDGET_MOVE_CAP*100)}% of the "
                    f"source budget per step."
                ),
                point=extra,
                confidence=conf,
                confidence_reason=conf_reason,
                urgency=1.0,
                mae_ratio=mae_ratio,
                evidence_ref="adsets",
                evidence={
                    "kind": "adset_pair",
                    "source": {
                        "adset_id": source_id,
                        "adset_name": d.adset_label(source_id),
                        "roas": round(float(source.roas), 2),
                        "spend_aed": round(float(source.spend), 2),
                        "audience_type": source.audience,
                    },
                    "target": {
                        "adset_id": target_id,
                        "adset_name": d.adset_label(target_id),
                        "roas": round(float(target.roas), 2),
                        "spend_aed": round(float(target.spend), 2),
                        "audience_type": target.audience,
                    },
                    "moved_aed": round(moved, 2),
                    "formula": (
                        f"Extra revenue = moved AED x (target ROAS - source ROAS) x "
                        f"{DIMINISHING_RETURNS} diminishing returns factor"
                    ),
                },
                affected_ids=[source_id, target_id],
                metric="revenue",
                margin_pct=margin_of(w90[w90.adset_id == target_id]),
            )
        )

    # --- 3. New creative from a driver the account underuses --------------
    account_roas = float(roas(d.window(30)))
    underused = [
        f
        for f in drivers["all_features"]
        if f["direction"] == "positive"
        and f["feature"] in CREATIVE_FEATURES
        and f["spend_share_pct"] < 20
        and f["ad_weeks"] >= 10
    ][:3]
    for f in underused:
        # Two estimates of the same lift: what the model attributes to this
        # feature, and what the cell actually returned above the account. Take
        # the smaller, because a test budget cannot beat either.
        observed_lift = max(f["observed_roas"] - account_roas, 0.0)
        lift = min(f["mean_shap"], observed_lift)
        # A lift the model cannot separate from its own error is not a
        # finding. At a holdout MAE of 1.57 ROAS, a +0.05x effect is noise,
        # and an action built on it would read as advice without evidence.
        if lift < drivers["model"]["mae"] * DRIVER_MIN_LIFT_SHARE:
            continue
        extra = test_budget * lift
        if extra < MIN_ACTION_AED:
            continue
        cell = d.window(90)
        cell = cell[cell[f["feature"]].astype(str) == f["value"]]
        purchases = int(cell.purchases.sum())
        conf, conf_reason = grade(purchases, "new_creative_from_driver", ledger, mae_ratio)
        actions.append(
            make_action(
                aid=next_id(),
                atype="new_creative_from_driver",
                title=f"Test more {f['label'].lower()} creative",
                reason=(
                    f"{f['sentence']} It carries {f['spend_share_pct']:.0f}% of spend and "
                    f"returns {f['observed_roas']:.2f}x where the account averages "
                    f"{account_roas:.2f}x. Moving {aed(test_budget)} a month behind it adds "
                    f"about {lift:.2f}x on that spend."
                ),
                point=extra,
                confidence=conf,
                confidence_reason=conf_reason,
                urgency=1.0,
                mae_ratio=mae_ratio,
                evidence_ref="drivers",
                evidence={
                    "kind": "driver",
                    "feature": f["feature"],
                    "value": f["value"],
                    "mean_shap": f["mean_shap"],
                    "spend_share_pct": f["spend_share_pct"],
                    "observed_roas": f["observed_roas"],
                    "ad_weeks": f["ad_weeks"],
                    "test_budget_aed": round(test_budget, 2),
                    "applied_lift": round(lift, 3),
                    "account_roas": round(account_roas, 2),
                    "formula": (
                        "Extra revenue = test budget x ROAS lift, where the lift is the "
                        "lower of the model's SHAP estimate and the cell's observed ROAS "
                        "above the account average"
                    ),
                },
                affected_ids=[],
                metric="revenue",
                margin_pct=margin_of(cell),
            )
        )

    # --- 4. Close a market gap --------------------------------------------
    for cell in gaps["top_gaps"][:MAX_GAP_ACTIONS]:
        b_roas = cell["brand_roas"] or 0
        # The test budget is moved from somewhere, so only the ROAS above the
        # account average is new money.
        extra = test_budget * max(b_roas - account_roas, 0.0) * NOVELTY_DISCOUNT
        if extra < MIN_ACTION_AED:
            continue
        # The brand's own ads in this cell, used to weight contribution margin
        # by the discount those ads carry.
        brand_cell_rows = w90[
            (w90.offer_type == cell["offer_type"])
            & (w90.language == cell["language"])
        ]
        fmt_label = (
            f" as {label_for('format', cell['best_format']).lower()}"
            if cell.get("best_format")
            else ""
        )
        name = (
            f"{label_for('offer_type', cell['offer_type']).lower()} in "
            f"{label_for('language', cell['language'])}{fmt_label}"
        )
        purchases = int(cell["brand_purchases"])
        conf, conf_reason = grade(purchases, "close_market_gap", ledger, mae_ratio)
        actions.append(
            make_action(
                aid=next_id(),
                atype="close_market_gap",
                title=f"Run {name}",
                reason=(
                    f"Only {cell['competitor_ads']} of {competitors['total_ads']} competitor ads "
                    f"occupy this cell, and the account's own prospecting already returns "
                    f"{b_roas:.2f}x there against {account_roas:.2f}x overall, on "
                    f"{cell['brand_purchases']} purchases across {cell['brand_ads']} ads. A novelty "
                    f"discount of {NOVELTY_DISCOUNT:.0%} is applied because the cell is thinly tested."
                ),
                point=extra,
                confidence=conf,
                confidence_reason=conf_reason,
                urgency=1.0,
                mae_ratio=mae_ratio,
                evidence_ref="gaps",
                evidence={
                    "kind": "gap_cell",
                    "cell": cell,
                    "test_budget_aed": round(test_budget, 2),
                    "account_roas": round(account_roas, 2),
                    "formula": (
                        f"Extra revenue = test budget x (brand ROAS in the cell - account "
                        f"ROAS) x {NOVELTY_DISCOUNT} novelty discount. The budget is moved "
                        f"rather than added, so only ROAS above the account average counts."
                    ),
                },
                affected_ids=[],
                metric="revenue",
                margin_pct=margin_of(brand_cell_rows),
            )
        )

    # --- 5. Seasonal prep --------------------------------------------------
    occasion_for_event = {
        "Ramadan and Eid season": "ramadan",
        "Ramadan begins": "ramadan",
        "Eid Al Fitr": "eid",
        "Eid Al Adha": "eid",
        "Dubai Shopping Festival": "dsf",
    }
    # What being ready was worth last time. During the brand's own peak (White
    # Friday into Eid Al Etihad) compare ads that carried an occasion tag with
    # ads that did not. The difference is the ROAS advantage of being prepared,
    # which is what this action buys. Gross peak revenue is not the prize: that
    # revenue arrives whether or not the creative is occasion specific.
    # Only a consistently positive advantage may carry an AED figure, and only
    # at its weakest reading across windows. See occasion_advantage.
    adv = occasion_advantage(d)
    occasion_roas_delta = adv["claimed_delta"]
    peak = d.df[(d.df.date >= "2026-11-26") & (d.df.date <= "2026-12-03")]

    seen_occasions: set[str] = set()
    claimed_windows: list[tuple[pd.Timestamp, pd.Timestamp]] = []
    for _, e in d.calendar.iterrows():
        occ = occasion_for_event.get(e.event)
        if occ is None or occ in seen_occasions:
            continue
        start = pd.Timestamp(e.start_date)
        end = pd.Timestamp(e.end_date)
        days_until = int((start - d.today).days)
        if not (0 <= days_until <= SEASONAL_LEAD_DAYS):
            continue
        # Calendar windows nest: Eid Al Fitr, 9 to 10 Mar 2027, sits inside
        # the Ramadan and Eid season, 8 Feb to 14 Mar. Raising an action for
        # both would count the same days, and the same spend, twice.
        if any(start <= w_end and end >= w_start for w_start, w_end in claimed_windows):
            continue
        event_days = max((end - start).days + 1, 1)
        ready = d.window(30)
        ready_share = float(
            ready[ready.occasion == occ].spend_aed.sum() / max(ready.spend_aed.sum(), 1)
        )
        if ready_share >= 0.05:
            continue
        seen_occasions.add(occ)
        claimed_windows.append((start, end))
        # Stated as a monthly rate, like every other action, so the totals
        # stay in one unit and can be added. The season runs longer or
        # shorter than a month, so the whole window total is carried beside
        # it rather than summed into the monthly figure.
        # The readiness gap is measured either way. Whether it can be priced
        # is a separate question, and in this account it cannot: the advantage
        # occasion tagged creative held changes sign depending on where the
        # peak window is drawn. So the action is raised on the measured gap,
        # and the AED figure is attached only when the advantage is stable.
        claimable = bool(adv["claimable"]) and occasion_roas_delta > 0
        prize = monthly_spend * occasion_roas_delta * (1 - ready_share)
        season_total = prize * event_days / 30.0
        if claimable and prize < MIN_ACTION_AED:
            continue
        purchases = int(peak.purchases.sum())
        conf, conf_reason = grade(purchases, "seasonal_prep", ledger, mae_ratio)
        urgency = float(np.clip(1.0 + (SEASONAL_LEAD_DAYS - days_until) / SEASONAL_LEAD_DAYS, 1.0, 2.0))
        moon = " The exact date depends on moon sighting." if e.moon_sighting == "yes" else ""
        window = (
            f"{e.event} runs {start.strftime('%d %b')} to "
            f"{end.strftime('%d %b %Y')}, {event_days} days, and "
            f"{ready_share*100:.0f}% of current spend sits behind creative tagged for it."
        )
        if claimable:
            reason = (
                f"{window} In the account's own Nov to Dec peak, occasion tagged ads "
                f"returned {occasion_roas_delta:+.2f}x more than untagged ads on the "
                f"same days. The figure shown is a monthly rate, so the whole window "
                f"is worth about {aed(season_total)} for the season.{moon}"
            )
            conf_text = conf_reason
        else:
            reason = (
                f"{window} No AED figure is attached. Whether occasion tagged creative "
                f"beats untagged creative in this account depends on where the peak "
                f"window is drawn: the advantage runs from {adv['min_delta']:+.2f}x to "
                f"{adv['max_delta']:+.2f}x across {adv['windows_tested']} windows of the "
                f"same season, so it changes sign and is noise. The readiness gap above "
                f"is measured, and lead time is the thing to act on.{moon}"
            )
            conf_text = (
                "the readiness gap is measured directly from spend, but the payoff is "
                "not estimated, so this action carries no AED figure"
            )
            conf = "low"
        actions.append(
            make_action(
                aid=next_id(),
                atype="seasonal_prep",
                title=f"Build {e.event} creative, {days_until} days out",
                reason=reason,
                point=prize if claimable else 0.0,
                confidence=conf,
                confidence_reason=conf_text,
                urgency=urgency,
                mae_ratio=mae_ratio,
                evidence_ref="calendar",
                evidence={
                    "kind": "calendar_event",
                    "event": e.event,
                    "start_date": e.start_date,
                    "end_date": e.end_date,
                    "days_until": days_until,
                    "window_days": event_days,
                    "season_total_aed": round(season_total, 2) if claimable else None,
                    "source_url": e.source_url,
                    "moon_sighting": e.moon_sighting == "yes",
                    "occasion_roas_delta": round(occasion_roas_delta, 3) if claimable else None,
                    "occasion_advantage_min": round(float(adv["min_delta"]), 3),
                    "occasion_advantage_max": round(float(adv["max_delta"]), 3),
                    "windows_tested": int(adv["windows_tested"]),
                    "monthly_spend_aed": round(monthly_spend, 2),
                    "ready_share_pct": round(ready_share * 100, 1),
                    "impact_estimated": claimable,
                    "formula": (
                        "Extra revenue a month = a month of spend x the ROAS advantage "
                        "occasion tagged creative held in the last comparable season x "
                        "the share of spend not yet ready. The season total scales that "
                        "monthly rate by the length of the window."
                        if claimable
                        else "No formula applies. The advantage this action would be "
                        "priced on is not stable across windows of the same season, so "
                        "no AED figure is computed and none is shown."
                    ),
                },
                affected_ids=[],
                metric="revenue",
                margin_pct=margin_of(peak) if claimable else None,
                impact_estimated=claimable,
            )
        )

    # --- 6. Offer correction ----------------------------------------------
    deep = w90[w90.discount_pct > 30]
    modest = w90[(w90.discount_pct.between(15, 20)) & (w90.offer_type == "gift")]
    if len(deep) and len(modest):
        deep_roas, modest_roas = roas(deep), roas(modest)
        if modest_roas >= deep_roas * 0.95:
            avg_deep = float(
                (deep.discount_pct * deep.spend_aed).sum() / deep.spend_aed.sum()
            )
            avg_modest = float(
                (modest.discount_pct * modest.spend_aed).sum() / modest.spend_aed.sum()
            )
            monthly_rev = float(deep.revenue_aed.sum()) / 3.0
            discount_gap = (avg_deep - avg_modest) / 100.0
            saving = monthly_rev * discount_gap
            # Contribution margin collapses faster than the headline discount:
            # cost is half of the full price whatever the discount.
            # The sentence below rounds the discount to a whole number, so the
            # margin and breakeven it quotes are computed at that same rounded
            # figure. Quoting 40% off beside a breakeven worked out at 39.6%
            # printed 5.9x where every other surface showed 6.0x.
            shown_deep = round(avg_deep)
            margin_deep = contribution_margin(shown_deep)
            be_deep = breakeven_for(shown_deep)
            purchases = int(deep.purchases.sum())
            conf, conf_reason = grade(purchases, "offer_correction", ledger, mae_ratio)
            actions.append(
                make_action(
                    aid=next_id(),
                    atype="offer_correction",
                    title=f"Cut the {shown_deep:.0f}% discount back to {avg_modest:.0f}% plus a gift",
                    reason=(
                        f"Ads above 30% off return {deep_roas:.2f}x while {avg_modest:.0f}% off with a "
                        f"gift returns {modest_roas:.2f}x. At {shown_deep:.0f}% off the contribution "
                        f"margin falls to {margin_deep*100:.0f}%, so breakeven rises to "
                        f"{be_deep:.1f}x and the deep discount does not clear it."
                    ),
                    point=saving,
                    confidence=conf,
                    confidence_reason=conf_reason,
                    urgency=1.1,
                    mae_ratio=mae_ratio,
                    evidence_ref="offers",
                    evidence={
                        "kind": "offer_comparison",
                        "deep": {
                            "avg_discount_pct": round(avg_deep, 1),
                            "shown_discount_pct": int(shown_deep),
                            "roas": round(deep_roas, 2),
                            "spend_aed": round(float(deep.spend_aed.sum()), 2),
                            "margin_pct": round(margin_deep * 100, 1),
                            "breakeven_roas": round(be_deep, 2),
                        },
                        "modest": {
                            "avg_discount_pct": round(avg_modest, 1),
                            "roas": round(modest_roas, 2),
                            "spend_aed": round(float(modest.spend_aed.sum()), 2),
                        },
                        "formula": "Margin saved = monthly revenue on deep discounts x discount gap",
                    },
                    affected_ids=sorted(deep.ad_id.unique().tolist()),
                    metric="saving",
                )
            )

    # An action with no AED figure cannot be ranked against one that has a
    # figure, so it is not ranked by a priority of zero and buried. Priced
    # actions are ordered by priority, then the unpriced ones by urgency.
    actions.sort(
        key=lambda a: (
            not a["impact_estimated"],
            -a["priority"] if a["impact_estimated"] else -a["urgency"],
        )
    )
    for rank, a in enumerate(actions, start=1):
        a["rank"] = rank
    priced = [a for a in actions if a["impact_estimated"]]

    return {
        "actions": actions,
        # Every figure below is contribution margin AED a month, so the parts
        # add up to the whole. The gross revenue those actions move is carried
        # separately, and is never added to a margin figure.
        "unit": "contribution_margin_aed_per_month",
        "totals": {
            "count": len(actions),
            # Only the priced actions are summed. The rest are counted, so the
            # range is never read as covering every action on the page.
            "priced_count": len(priced),
            "unpriced_count": len(actions) - len(priced),
            "impact_low_aed": round(sum(a["impact_low_aed"] for a in priced), 2),
            "impact_high_aed": round(sum(a["impact_high_aed"] for a in priced), 2),
            "impact_point_aed": round(sum(a["impact_point_aed"] for a in priced), 2),
            "from_growth_aed": round(
                sum(a["impact_point_aed"] for a in priced if a["metric"] == "revenue"), 2
            ),
            "from_saving_aed": round(
                sum(a["impact_point_aed"] for a in priced if a["metric"] == "saving"), 2
            ),
            "gross_revenue_moved_aed": round(
                sum(a["impact_revenue_aed"] for a in priced), 2
            ),
        },
        "by_type": [
            {
                "type": t,
                "label": ACTION_LABELS[t],
                "count": sum(1 for a in actions if a["type"] == t),
                "impact_point_aed": round(
                    sum(a["impact_point_aed"] for a in actions if a["type"] == t), 2
                ),
            }
            for t in ACTION_LABELS
        ],
        "score_formula": "priority = expected impact AED x confidence weight x urgency",
        "confidence_weights": CONFIDENCE_WEIGHT,
        "guardrails": [
            f"Budget moves are capped at {int(BUDGET_MOVE_CAP*100)}% of the source budget per step.",
            "Nothing is applied automatically. Every action needs approval.",
            "No action recommends copying a competitor's wording, prices or trademarks.",
            "Any action whose evidence is below the minimum data threshold is marked low confidence.",
        ],
    }


# ---------------------------------------------------------------------------
# meta.json: what is real, what is simulated, and every assumption
# ---------------------------------------------------------------------------


def build_meta(d: Data, drivers: dict) -> dict[str, Any]:
    return {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "seed": SEED,
        "brand_name": BRAND_NAME,
        "brand_is_simulated": True,
        "competitor_source": d.comp_report.source,
        "competitor_snapshot_date": d.comp_report.snapshot_date,
        "competitor_ads": int(len(d.competitors)),
        "competitor_brands": int(d.competitors.brand.nunique()),
        "period": {
            "start": d.start.strftime("%Y-%m-%d"),
            "end": d.end.strftime("%Y-%m-%d"),
            "days": int((d.end - d.start).days + 1),
        },
        "counts": {
            "campaigns": int(d.ads.campaign_id.nunique()),
            "adsets": int(d.ads.adset_id.nunique()),
            "ads": int(d.ads.ad_id.nunique()),
            "ad_days": int(len(d.ads)),
        },
        "data_sources": [
            {
                "layer": "Own performance",
                "source": "Meta Marketing API, Insights endpoint",
                "status": "simulated",
                "gives": "Spend, impressions, reach, frequency, clicks, actions, revenue",
                "limit": "Asset breakdowns cover only impressions, clicks, spend, reach, actions and action values. Default attribution is 7 day click.",
                "note": "Column names match the API, so a real export plugs in without a schema change.",
            },
            {
                "layer": "Competitor ads, Meta",
                "source": "Meta Ad Library website",
                "status": d.comp_report.source,
                "gives": "Creative, copy, page, platforms, start date",
                "limit": "No spend, reach or impressions for commercial ads. Outside the EU inactive commercial ads are not kept, so duration needs repeated snapshots.",
                "note": "Days live, format, language, offer, hook, occasion and ad count are the only competitor signals used.",
            },
            {
                "layer": "Competitor ads, TikTok",
                "source": "TikTok Creative Center, Top Ads",
                "status": "roadmap",
                "gives": "High performing ads by region, industry and objective",
                "limit": "No spend. UAE is one of the regions in the Top Ads filter.",
                "note": "Not in the prototype.",
            },
            {
                "layer": "Competitor ads, Google",
                "source": "Google Ads Transparency Center",
                "status": "roadmap",
                "gives": "Advertiser, verified location, ads by date and location",
                "limit": "No spend. Recipient counts only in some regions.",
                "note": "Not in the prototype.",
            },
            {
                "layer": "Calendar",
                "source": (
                    "UAE government public holiday schedule, Khaleej Times and "
                    "Gulf News date reports"
                ),
                "status": "real",
                "gives": "Festival, sale and religious dates with source links",
                "limit": (
                    "Moon sighting can shift Ramadan and Eid by a day. White Friday "
                    "is estimated and has no official date, so it carries no source."
                ),
                "note": (
                    "Dates are real. Each row records how its date is known: fixed, "
                    "announced, moon sighting or estimated."
                ),
            },
            {
                "layer": "Commerce",
                "source": "Shopify or WooCommerce",
                "status": "simulated",
                "gives": "Orders, AOV, new versus returning customer, margin",
                "limit": "Needs brand consent to connect.",
                "note": "Margin is assumed at 50% in the prototype.",
            },
        ],
        "assumptions": [
            {
                "key": "impact_unit",
                "label": "Impact unit",
                "value": "Contribution margin",
                "note": (
                    "Every action impact is AED of contribution margin a month, so "
                    "the actions can be added together. Revenue and margin are "
                    "different units: an action that grows revenue is converted at "
                    "the margin that revenue earns after its discount."
                ),
            },
            {
                "key": "gross_margin",
                "label": "Gross margin",
                "value": f"{GROSS_MARGIN:.0%}",
                "note": "Assumed for the simulated brand. Sets breakeven ROAS.",
            },
            {
                "key": "breakeven_roas",
                "label": "Breakeven ROAS at full price",
                "value": f"{BREAKEVEN_ROAS:.1f}x",
                "note": (
                    "1 / gross margin, and only correct at full price. A discount "
                    "comes out of margin, so each ad is judged against its own bar: "
                    f"{breakeven_for(15):.2f}x at 15% off, {breakeven_for(30):.2f}x at "
                    f"30% off, {breakeven_for(40):.2f}x at 40% off. Not an industry "
                    "benchmark."
                ),
            },
            {
                "key": "fatigue_ctr_drop",
                "label": "Fatigue CTR drop",
                "value": f"{FATIGUE_CTR_DROP:.0%}",
                "note": "Starting threshold, configurable, not an industry fact.",
            },
            {
                "key": "fatigue_frequency",
                "label": "Fatigue frequency",
                "value": f"{FATIGUE_FREQUENCY}",
                "note": "Lifetime frequency above this counts toward the flag.",
            },
            {
                "key": "learning_days",
                "label": "Learning phase",
                "value": f"{LEARNING_DAYS} days",
                "note": "Ads younger than this are excluded from waste and pause actions.",
            },
            {
                "key": "diminishing_returns",
                "label": "Diminishing returns factor",
                "value": f"{DIMINISHING_RETURNS}",
                "note": "Applied to moved budget, because the receiving ad set will not hold its ROAS at a higher spend.",
            },
            {
                "key": "budget_move_cap",
                "label": "Budget move cap",
                "value": f"{BUDGET_MOVE_CAP:.0%}",
                "note": "Matches the cap Spotnxt publishes.",
            },
            {
                "key": "novelty_discount",
                "label": "Novelty discount",
                "value": f"{NOVELTY_DISCOUNT}",
                "note": "Applied to gap cells, which are thinly tested by definition.",
            },
            {
                "key": "test_budget_share",
                "label": "Test budget",
                "value": f"{TEST_BUDGET_SHARE:.0%} of monthly spend",
                "note": "The budget assumed behind a new creative or gap test.",
            },
            {
                "key": "seasonal_lead",
                "label": "Seasonal lead time",
                "value": f"{SEASONAL_LEAD_DAYS} days",
                "note": "How far ahead a calendar event raises an action.",
            },
            {
                "key": "min_panel_spend",
                "label": "Minimum ad week spend",
                "value": f"AED {MIN_PANEL_SPEND:.0f}",
                "note": "An ad week below this is left out of the driver model, because its ROAS is too noisy to learn from.",
            },
            {
                "key": "holdout",
                "label": "Driver model holdout",
                "value": f"last 4 weeks, R2 {drivers['model']['r2']:.2f}, MAE {drivers['model']['mae']:.2f}",
                "note": "Time based split. Reported as measured, not tuned to look good.",
            },
        ],
        "limits": [
            "No competitor spend data exists for commercial ads, so a long running ad is a proxy for a profitable one, not a measurement.",
            "Meta's default attribution is 7 day click, so these numbers differ from a Shopify report. The ledger uses the same window throughout.",
            "Small accounts carry thin data. Confidence drops rather than the threshold moving.",
            "Tagger errors, Arabic copy especially, skew the driver model. A human can correct a tag and the correction is logged.",
            "Scraping the Ad Library at scale may conflict with Meta's terms, so the prototype uses a small manual sample.",
            "Synthetic data can make any model look good. The brand data here is labelled, the planted patterns are moderate, and holdout error is reported as measured.",
        ],
        "production_path": [
            "Connect the Meta Marketing API for live own performance, replacing the simulated layer.",
            "Snapshot the Ad Library weekly so start date becomes days live and stopped ads are caught.",
            "Add TikTok Creative Center and Google Ads Transparency Center as competitor sources.",
            "Evaluate the Arabic aware tagger against 200 hand labelled ads.",
            "Send the top 3 actions as a WhatsApp or Slack digest.",
        ],
    }


# Windows used to test whether "occasion tagged creative wins" is a real
# effect or an artefact of where the window was drawn.
OCCASION_TEST_WINDOWS = [
    ("2026-11-26", "2026-11-30"),  # White Friday
    ("2026-12-02", "2026-12-03"),  # Eid Al Etihad
    ("2026-11-24", "2026-12-04"),  # both, loosely bracketed
    ("2026-11-20", "2026-12-10"),  # both, widely bracketed
    ("2026-11-01", "2026-12-13"),  # the whole peak season
]


def occasion_advantage(d: Data) -> dict[str, Any]:
    """Does occasion tagged creative actually beat untagged creative?

    Measured across several windows rather than one. On this account the
    answer swings between -0.50x and +0.42x depending only on where the
    window is drawn, which means the effect is noise, not signal. An AED
    figure built on a single favourable window would be unfounded, so the
    claim is only allowed when every window agrees, and the smallest of
    them is what gets used.
    """
    per_window = []
    for lo, hi in OCCASION_TEST_WINDOWS:
        w = d.df[(d.df.date >= lo) & (d.df.date <= hi)]
        tagged = w[w.occasion != "none"]
        plain = w[w.occasion == "none"]
        if not len(tagged) or not len(plain):
            continue
        per_window.append(
            {
                "window": f"{lo} to {hi}",
                "delta": round(float(roas(tagged) - roas(plain)), 3),
                "tagged_rows": int(len(tagged)),
                "plain_rows": int(len(plain)),
            }
        )
    deltas = [w["delta"] for w in per_window]
    consistent = bool(deltas) and all(x > 0 for x in deltas)
    return {
        "per_window": per_window,
        "min_delta": round(min(deltas), 3) if deltas else 0.0,
        "max_delta": round(max(deltas), 3) if deltas else 0.0,
        "windows_tested": len(per_window),
        # Only a consistently positive effect may carry money, and then only
        # at its weakest reading.
        "claimable": consistent,
        "claimed_delta": round(min(deltas), 3) if consistent else 0.0,
    }


def build_calendar_readiness(d: Data) -> dict[str, Any]:
    """What is coming, how ready the account is, and what cannot be claimed.

    The seasonal_prep action only fires where the account's own history shows
    occasion tagged creative beating untagged creative. In this account it
    does not, so no AED figure is claimed for a season. Saying nothing at all
    is the wrong answer though: Ramadan is the largest window in the UAE
    retail year and the account has no creative tagged for it. This block
    reports the dates, the lead time and the readiness, and says plainly why
    there is no number attached.
    """
    occasion_for_event = {
        "Ramadan and Eid season": "ramadan",
        "Ramadan begins": "ramadan",
        "Eid Al Fitr": "eid",
        "Eid Al Adha": "eid",
        "Dubai Shopping Festival": "dsf",
        "Dubai Summer Surprises": "dss",
    }
    adv = occasion_advantage(d)
    recent = d.window(30)
    total_spend = max(float(recent.spend_aed.sum()), 1.0)

    rows = []
    seen: set[str] = set()
    for _, e in d.calendar.iterrows():
        start = pd.Timestamp(e.start_date)
        days_until = int((start - d.today).days)
        if days_until < 0:
            continue
        occ = occasion_for_event.get(e.event)
        key = occ or e.event
        if key in seen:
            continue
        seen.add(key)
        share = (
            float(recent[recent.occasion == occ].spend_aed.sum()) / total_spend * 100
            if occ
            else 0.0
        )
        rows.append(
            {
                "event": e.event,
                "start_date": e.start_date,
                "end_date": e.end_date,
                "days_until": days_until,
                "date_basis": getattr(e, "date_basis", "announced"),
                "basis_note": getattr(e, "basis_note", ""),
                "moon_sighting": e.moon_sighting == "yes",
                "source_url": e.source_url or None,
                "occasion_tag": occ,
                "ready_spend_share_pct": round(share, 1),
                "lead_days_remaining": max(days_until, 0),
            }
        )
    rows.sort(key=lambda r: r["days_until"])

    return {
        "today": d.today.strftime("%Y-%m-%d"),
        "lead_window_days": SEASONAL_LEAD_DAYS,
        "events": rows[:4],
        "occasion_advantage": adv,
        "impact_claimable": adv["claimable"],
        # The reason an AED figure is absent, stated rather than implied.
        "no_claim_reason": (
            "Whether occasion tagged creative beats untagged creative in this "
            f"account depends on where the window is drawn: the advantage runs "
            f"from {adv['min_delta']:+.2f}x to {adv['max_delta']:+.2f}x across "
            f"{len(adv['per_window'])} windows of its own peak season. An effect "
            "that changes sign with the window is noise, so it cannot be used "
            "to price a season here."
        )
        if not adv["claimable"]
        else "",
    }


def waste_coverage(actions: dict, waste_30d: float) -> dict[str, Any]:
    """How much of the wasted spend the plan actually reaches.

    Pausing and offer correction act directly on spend that is not clearing
    its own breakeven. Everything else grows or moves budget and does not
    touch the existing waste. Reporting the total without this split invites
    the reader to assume the plan addresses all of it.
    """
    direct = [a for a in actions["actions"] if a["type"] in ("pause_fatigued", "offer_correction")]
    addressed = sum(
        float(a["evidence"].get("next_30_day_spend_aed", 0.0))
        for a in direct
        if a["type"] == "pause_fatigued"
    )
    addressed += sum(
        float(a["evidence"].get("deep", {}).get("spend_aed", 0.0)) / 3.0
        for a in direct
        if a["type"] == "offer_correction"
    )
    addressed = min(addressed, waste_30d)
    return {
        "waste_30d_aed": round(waste_30d, 2),
        "addressed_aed": round(addressed, 2),
        "addressed_pct": round(addressed / waste_30d * 100, 1) if waste_30d else 0.0,
        "remaining_aed": round(max(waste_30d - addressed, 0.0), 2),
        "action_count": len(direct),
    }


def build_headline(kpi_waste: float, actions: dict, monthly_spend: float) -> str:
    """The one line that has to survive being read first.

    It names its unit. The figure is contribution margin a month, which is
    what the brand banks, not revenue: revenue and margin saved cannot be
    added, and the range below is the sum of one unit only.
    """
    t = actions["totals"]
    # The count in the sentence is the count the range covers. Saying ten
    # actions are worth a range that only eight of them produced would be the
    # same unit error the range itself was built to avoid.
    extra = (
        " One further action rests on measured evidence but carries no AED figure."
        if t["unpriced_count"] == 1
        else (
            f" {t['unpriced_count']} further actions rest on measured evidence but "
            f"carry no AED figure."
            if t["unpriced_count"] > 1
            else ""
        )
    )
    return (
        f"{aed(kpi_waste)} of the last 30 days of spend went to ads that did not "
        f"clear their own breakeven. {t['priced_count']} actions could be worth about "
        f"{aed(t['impact_low_aed'])} to {aed(t['impact_high_aed'])} a month in "
        f"contribution margin.{extra}"
    )


def main() -> None:
    _console.setup()
    print("loading data")
    d = Data()
    for line in d.comp_report.lines():
        print(line)

    print("running detectors")
    waste = wasted_spend_series(d)
    fatigue = build_fatigue(d)
    print(f"  fatigue      {fatigue['counts']}")
    panel = build_panel(d)
    drivers = build_drivers(d, panel)
    m = drivers["model"]
    print(
        f"  drivers      {m['rows_total']} ad weeks, holdout R2 {m['r2']:.2f}, "
        f"MAE {m['mae']:.2f} against a {m['baseline_mae']:.2f} baseline"
    )
    competitors = build_competitors(d)
    print(f"  competitors  {competitors['total_ads']} ads, {competitors['long_running_count']} live 30+ days")
    gaps = build_gaps(d)
    print(f"  gaps         {gaps['counts']}")
    ledger = build_ledger()

    print("scoring actions")
    actions = build_actions(d, fatigue, drivers, gaps, competitors, ledger, waste)
    print(f"  {actions['totals']['count']} actions, "
          f"AED {actions['totals']['impact_low_aed']:,.0f} to "
          f"{actions['totals']['impact_high_aed']:,.0f} a month")

    monthly_spend = float(d.window(30).spend_aed.sum())
    hi = d.end
    lo = hi - pd.Timedelta(days=29)
    waste30 = float(waste[(waste.date >= lo) & (waste.date <= hi)].wasted_aed.sum())
    kpis = build_kpis(d, waste, build_headline(waste30, actions, monthly_spend))
    kpis["upcoming"] = build_calendar_readiness(d)
    kpis["waste_coverage"] = waste_coverage(actions, waste30)
    meta = build_meta(d, drivers)

    print("writing json")
    write_json("kpis.json", kpis)
    write_json("drivers.json", drivers)
    write_json("fatigue.json", fatigue)
    write_json("competitors.json", competitors)
    write_json("gaps.json", gaps)
    write_json("actions.json", actions)
    write_json("ledger.json", ledger)
    write_json("meta.json", meta)
    print(f"\n{kpis['headline']}")


if __name__ == "__main__":
    main()
