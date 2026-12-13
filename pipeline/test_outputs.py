"""
test_outputs.py: checks every JSON the pipeline writes.

Run with `python pipeline/test_outputs.py`. Exits non-zero on the first
failure, so run_all.sh stops rather than publishing a broken build.

What it checks: the files exist, the keys the web app reads are present, no
NaN or infinity anywhere, action impacts are non-negative and sorted by
priority, and the figures agree with each other.
"""

from __future__ import annotations

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(os.path.dirname(HERE), "web", "public", "data")

FILES = {
    "kpis.json": ["headline", "period", "cards", "daily", "events", "secondary"],
    "drivers.json": ["model", "features", "all_features", "conclusion"],
    "fatigue.json": ["breakeven_roas", "thresholds", "ads", "counts"],
    "competitors.json": ["source", "total_ads", "brands", "shares", "long_running"],
    "gaps.json": ["grid", "cells", "top_gaps", "thresholds", "counts"],
    "actions.json": ["actions", "totals", "by_type", "guardrails"],
    "ledger.json": ["actions", "hit_rate_by_type", "summary"],
    "meta.json": ["generated_at", "seed", "data_sources", "assumptions", "limits"],
}

failures: list[str] = []
checks = 0


def check(condition: bool, message: str) -> None:
    global checks
    checks += 1
    if not condition:
        failures.append(message)


def find_bad_numbers(node, path="") -> list[str]:
    bad = []
    if isinstance(node, dict):
        for k, v in node.items():
            bad += find_bad_numbers(v, f"{path}.{k}")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            bad += find_bad_numbers(v, f"{path}[{i}]")
    elif isinstance(node, float):
        if math.isnan(node) or math.isinf(node):
            bad.append(path)
    return bad


def main() -> int:
    loaded = {}
    for name, keys in FILES.items():
        path = os.path.join(DATA_DIR, name)
        check(os.path.exists(path), f"{name} is missing. Run analyse.py first.")
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8") as fh:
            payload = json.load(fh)
        loaded[name] = payload
        for key in keys:
            check(key in payload, f"{name} is missing the key '{key}'")
        bad = find_bad_numbers(payload, name)
        check(not bad, f"{name} contains NaN or infinity at: {', '.join(bad[:5])}")

    if "actions.json" in loaded:
        actions = loaded["actions.json"]["actions"]
        totals = loaded["actions.json"]["totals"]
        check(8 <= len(actions) <= 12, f"expected 8 to 12 actions, got {len(actions)}")

        priorities = [a["priority"] for a in actions]
        check(
            priorities == sorted(priorities, reverse=True),
            "actions are not sorted by priority, highest first",
        )

        for a in actions:
            aid = a["id"]
            check(a["impact_low_aed"] >= 0, f"{aid} has a negative low impact")
            check(a["impact_high_aed"] >= 0, f"{aid} has a negative high impact")
            check(
                a["impact_low_aed"] <= a["impact_point_aed"] <= a["impact_high_aed"],
                f"{aid} impact range does not bracket its point estimate",
            )
            check(
                a["confidence"] in ("high", "medium", "low"),
                f"{aid} has confidence '{a['confidence']}'",
            )
            check(bool(a["title"].strip()), f"{aid} has an empty title")
            check(bool(a["reason"].strip()), f"{aid} has an empty reason")
            check("formula" in a["evidence"], f"{aid} evidence carries no formula")
            check("\u2014" not in a["title"] + a["reason"], f"{aid} copy contains an em dash")

        check(
            abs(totals["impact_low_aed"] - sum(a["impact_low_aed"] for a in actions)) < 1,
            "actions total low impact does not match the sum of the actions",
        )
        check(
            abs(totals["impact_high_aed"] - sum(a["impact_high_aed"] for a in actions)) < 1,
            "actions total high impact does not match the sum of the actions",
        )
        check(totals["count"] == len(actions), "actions total count is wrong")

    if "kpis.json" in loaded:
        kpis = loaded["kpis.json"]
        keys = {c["key"] for c in kpis["cards"]}
        check(
            keys == {"spend", "roas", "cpa", "wasted_spend"},
            f"KPI cards should be exactly spend, roas, cpa and wasted spend, got {sorted(keys)}",
        )
        for c in kpis["cards"]:
            check(c["value"] >= 0, f"KPI {c['key']} is negative")
            check(len(c["sparkline"]) > 0, f"KPI {c['key']} has an empty sparkline")
        check(len(kpis["daily"]) > 150, "the daily series is shorter than expected")
        check(bool(kpis["headline"].strip()), "the overview headline is empty")

    if "fatigue.json" in loaded:
        ads = loaded["fatigue.json"]["ads"]
        check(len(ads) > 0, "the fatigue table is empty")
        for a in ads:
            check(
                a["flag"] in ("fatigued", "watch", "healthy", "learning"),
                f"{a['ad_id']} has flag '{a['flag']}'",
            )
            check(a["spend_30d"] >= 0, f"{a['ad_id']} has negative spend")

    if "drivers.json" in loaded:
        model = loaded["drivers.json"]["model"]
        for key in ("r2", "mae", "rows_train", "rows_test"):
            check(key in model, f"drivers model is missing '{key}'")
        check(model["rows_test"] > 0, "the driver model has an empty holdout")
        check(0 < len(loaded["drivers.json"]["features"]) <= 12, "expected 1 to 12 drivers")

    if "ledger.json" in loaded:
        led = loaded["ledger.json"]
        check(len(led["actions"]) == 10, f"expected 10 ledger rows, got {len(led['actions'])}")
        for r in led["actions"]:
            check(r["expected_impact_aed"] > 0, f"{r['action_id']} has no forecast")
            check(r["measured_impact_aed"] >= 0, f"{r['action_id']} has a negative measurement")
        for h in led["hit_rate_by_type"]:
            check(0 <= h["hit_rate_pct"] <= 100, f"{h['type']} hit rate out of range")

    if "competitors.json" in loaded:
        comp = loaded["competitors.json"]
        check(comp["source"] in ("real", "simulated"), f"bad source '{comp['source']}'")
        check(comp["total_ads"] > 0, "no competitor ads loaded")
        for name, rows in comp["shares"].items():
            total = sum(r["pct"] for r in rows)
            check(abs(total - 100) < 1.5, f"competitor {name} shares sum to {total:.1f}%")

    print(f"{checks} checks run")
    if failures:
        print(f"\n{len(failures)} FAILED:")
        for f in failures:
            print(f"  - {f}")
        return 1
    print("all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
