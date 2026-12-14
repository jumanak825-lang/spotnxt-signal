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

    # ------------------------------------------------------------------
    # Unit integrity. Every one of these guards a mistake that was shipped
    # once: adding revenue to margin, judging a discounted ad against the
    # full price breakeven, labelling a Watch ad fatigued, citing a source
    # that does not cover the date, and counting brands from the wrong set.
    # ------------------------------------------------------------------
    if "actions.json" in loaded:
        act = loaded["actions.json"]
        t = act["totals"]
        check(
            act.get("unit") == "contribution_margin_aed_per_month",
            f"actions.json must declare its unit, got {act.get('unit')!r}",
        )
        parts = t["from_growth_aed"] + t["from_saving_aed"]
        check(
            abs(parts - t["impact_point_aed"]) < 1.0,
            f"totals do not reconcile: growth {t['from_growth_aed']:.2f} + saving "
            f"{t['from_saving_aed']:.2f} = {parts:.2f}, but point is "
            f"{t['impact_point_aed']:.2f}",
        )
        check(
            t["gross_revenue_moved_aed"] >= t["from_growth_aed"],
            "gross revenue moved should be at least the margin earned on it",
        )
        check(
            t["impact_point_aed"] < t["gross_revenue_moved_aed"] + t["from_saving_aed"] + 1,
            "the total looks like it still sums revenue and margin together",
        )
        for a in act["actions"]:
            if a["metric"] == "revenue":
                check(
                    a["margin_pct"] is not None and 0 < a["margin_pct"] <= 100,
                    f"{a['id']} is a revenue action with no usable margin",
                )
                expected = a["impact_revenue_aed"] * a["margin_pct"] / 100.0
                # margin_pct is published to one decimal, so recomputing from
                # it can only agree to within half that step on the revenue.
                tol = a["impact_revenue_aed"] * 0.0005 + 0.5
                check(
                    abs(expected - a["impact_point_aed"]) <= tol,
                    f"{a['id']}: {a['impact_revenue_aed']:.0f} x {a['margin_pct']}% "
                    f"should be {expected:.0f} within {tol:.1f}, got "
                    f"{a['impact_point_aed']:.0f}",
                )
            else:
                check(
                    a["impact_revenue_aed"] == 0,
                    f"{a['id']} is a saving action but carries gross revenue",
                )

    if "fatigue.json" in loaded:
        fat = loaded["fatigue.json"]
        for ad in fat["ads"]:
            be = ad["breakeven_roas"]
            check(
                abs(be - 2.0) < 0.01 if ad["discount_pct"] == 0 else be > 2.0,
                f"{ad['ad_id']} at {ad['discount_pct']}% off has breakeven {be}, "
                "which cannot be right: a discount can only raise it",
            )
            check(
                ad["below_breakeven"] == (ad["roas_14d"] < be),
                f"{ad['ad_id']} flag disagrees with its own breakeven: "
                f"{ad['roas_14d']}x against {be}x",
            )

    if "actions.json" in loaded and "fatigue.json" in loaded:
        flags = {a["ad_id"]: a["flag"] for a in loaded["fatigue.json"]["ads"]}
        for a in loaded["actions.json"]["actions"]:
            if a["type"] != "pause_fatigued":
                continue
            ids = a["evidence"]["ad_ids"]
            n_fat = sum(1 for i in ids if flags.get(i) == "fatigued")
            check(
                a["evidence"]["fatigued_count"] == n_fat,
                f"{a['id']} claims {a['evidence']['fatigued_count']} fatigued ads "
                f"but the fatigue table flags {n_fat}",
            )
            # The word "fatigued" in a title must not cover a Watch ad.
            if "fatigued" in a["title"].lower():
                check(
                    all(flags.get(i) == "fatigued" for i in ids),
                    f"{a['id']} says fatigued in its title but includes "
                    f"{[i for i in ids if flags.get(i) != 'fatigued']}",
                )

    if "kpis.json" in loaded:
        kp = loaded["kpis.json"]
        for e in kp["events"]:
            check(
                e.get("date_basis") in ("fixed", "announced", "moon_sighting", "estimated"),
                f"{e['event']} has no usable date_basis",
            )
            # An estimate has no published source, so it must not cite one.
            if e["date_basis"] == "estimated":
                check(
                    not e.get("source_url"),
                    f"{e['event']} is estimated but cites {e.get('source_url')}, "
                    "which cannot support it",
                )
            else:
                check(
                    bool(e.get("source_url")),
                    f"{e['event']} claims basis {e['date_basis']} with no source",
                )
        up = kp.get("upcoming")
        check(up is not None, "kpis.json carries no upcoming calendar block")
        if up:
            check(len(up["events"]) > 0, "no upcoming calendar events")
            check(
                all(e["days_until"] >= 0 for e in up["events"]),
                "an upcoming event is in the past",
            )
            if not up["impact_claimable"]:
                check(
                    len(up["no_claim_reason"]) > 40,
                    "no AED figure is claimed but no reason is given",
                )

    if "gaps.json" in loaded and "competitors.json" in loaded:
        brands = loaded["competitors.json"]["brand_count"]
        for cell in loaded["gaps.json"]["grid"]:
            cb = cell.get("competitor_brands")
            check(cb is not None, "a gap cell has no competitor_brands count")
            if cb is not None:
                check(
                    cb <= cell["competitor_ads"],
                    f"{cell['offer_type']}/{cell['language']}: {cell['competitor_ads']} "
                    f"ads cannot come from {cb} brands",
                )
                check(cb <= brands, "a cell has more brands than the whole set")

    # ------------------------------------------------------------------
    # Second review. One check per defect, so none can come back quietly.
    # ------------------------------------------------------------------
    if "kpis.json" in loaded:
        kp = loaded["kpis.json"]
        # 1. Eid Al Etihad is National Day, 2 and 3 December. Two days.
        eid = next((e for e in kp["events"] if e["event"] == "Eid Al Etihad"), None)
        check(eid is not None, "Eid Al Etihad is missing from the calendar")
        if eid:
            check(
                eid["start_date"] == "2026-12-02" and eid["end_date"] == "2026-12-03",
                f"Eid Al Etihad should run 2 to 3 Dec, got {eid['start_date']} to "
                f"{eid['end_date']}",
            )
            check(
                "Commemoration" not in eid["basis_note"],
                "Eid Al Etihad still claims Commemoration Day, which the cited "
                "u.ae page does not list under National Day",
            )
        # 7b. The waste the plan actually reaches is computed, not asserted.
        wc = kp.get("waste_coverage")
        check(wc is not None, "kpis.json carries no waste_coverage block")
        if wc:
            check(
                abs(wc["addressed_aed"] + wc["remaining_aed"] - wc["waste_30d_aed"]) < 1.0,
                "waste coverage parts do not add up to the waste total",
            )
            check(
                0 <= wc["addressed_pct"] <= 100,
                f"waste addressed share out of range: {wc['addressed_pct']}",
            )

    if "actions.json" in loaded:
        acts = loaded["actions.json"]["actions"]
        # 3. The action type label every surface renders.
        for a in acts:
            if a["type"] == "pause_fatigued":
                check(
                    a["type_label"] == "Pause underperforming ads",
                    f"{a['id']} still labelled {a['type_label']!r}",
                )
        # 4. The offer sentence must quote a breakeven computed at the
        #    discount it prints, not at the unrounded average behind it.
        import re as _re
        for a in acts:
            if a["type"] != "offer_correction":
                continue
            shown = a["evidence"]["deep"].get("shown_discount_pct")
            check(shown is not None, f"{a['id']} does not record the discount it shows")
            m = _re.search(r"At (\d+)% off", a["reason"])
            check(m is not None, f"{a['id']} reason does not state the discount")
            if m and shown is not None:
                check(
                    int(m.group(1)) == int(shown),
                    f"{a['id']} says {m.group(1)}% off but computed at {shown}%",
                )
            be = a["evidence"]["deep"]["breakeven_roas"]
            m2 = _re.search(r"breakeven rises to ([\d.]+)x", a["reason"])
            if m2:
                check(
                    abs(float(m2.group(1)) - round(be, 1)) < 0.05,
                    f"{a['id']} reason says {m2.group(1)}x but evidence says "
                    f"{be}x: the text and the table must agree",
                )
        # 5. Seasonal windows must not overlap, or the same days pay twice.
        windows = [
            (a["evidence"]["start_date"], a["evidence"]["end_date"])
            for a in acts
            if a["type"] == "seasonal_prep"
        ]
        for i, (s1, e1) in enumerate(windows):
            for s2, e2 in windows[i + 1 :]:
                check(
                    s1 > e2 or s2 > e1,
                    f"two seasonal actions overlap: {s1} to {e1} and {s2} to {e2}",
                )
        for a in acts:
            if a["type"] == "seasonal_prep":
                check(
                    "season_total_aed" in a["evidence"]
                    and "window_days" in a["evidence"],
                    f"{a['id']} does not say what the whole season is worth",
                )
        # 9. Titles read as a person would write them.
        for a in acts:
            check(
                not _re.search(r"\b(english|arabic|bilingual) copy\b", a["title"]),
                f"{a['id']} has an uncapitalised language: {a['title']!r}",
            )
            check(
                not _re.search(r"\bset_\d{3}_\d\b", a["title"]),
                f"{a['id']} prints a raw ad set id: {a['title']!r}",
            )

    # 6. A hit rate from a handful of measurements must not move confidence.
    if "ledger.json" in loaded and "actions.json" in loaded:
        led = loaded["ledger.json"]
        for h in led["hit_rate_by_type"]:
            check(
                "measured" in h and h["measured"] >= 1,
                f"{h['type']} reports a hit rate with no measured count",
            )
        thin = {h["type"] for h in led["hit_rate_by_type"] if h["measured"] < 5}
        for a in loaded["actions.json"]["actions"]:
            if a["type"] in thin:
                check(
                    "% of the time" not in a["confidence_reason"],
                    f"{a['id']} quotes a percentage hit rate off "
                    f"fewer than 5 measurements: {a['confidence_reason']!r}",
                )

    # 9. Competitor ad copy should not be one sentence repeated.
    if "competitors.json" in loaded:
        longest = loaded["competitors.json"]["long_running"][:12]
        heads = {r["headline"] for r in longest}
        check(
            len(heads) >= 3,
            f"the longest running table shows only {len(heads)} distinct "
            f"headlines across {len(longest)} ads",
        )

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
