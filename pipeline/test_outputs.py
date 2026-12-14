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
import re
import sys
from datetime import date
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(os.path.dirname(HERE), "web", "public", "data")
ROOT = Path(HERE).parent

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
            check(
                r["measured_impact_aed"] is None or r["measured_impact_aed"] >= 0,
                f"{r['action_id']} has a negative measurement",
            )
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
            if not a["impact_estimated"]:
                # An unpriced action has no revenue and no margin to check.
                # R3.2 below checks that every one of its figures is zero.
                continue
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
                "measured" in h,
                f"{h['type']} reports a hit rate with no measured count",
            )
            check(
                h["measured"] >= 1 or h["hit_rate_pct"] == 0,
                f"{h['type']} reports a hit rate of {h['hit_rate_pct']}% off "
                f"nothing measured",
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

    # --- round 3 ----------------------------------------------------------

    # R3.1 An event inside the seasonal lead window must raise an action, so
    # the promise in meta.json and the README is kept.
    if "kpis.json" in loaded and "actions.json" in loaded and "meta.json" in loaded:
        lead = next(
            (
                int(a["value"].split()[0])
                for a in loaded["meta.json"]["assumptions"]
                if a["key"] == "seasonal_lead"
            ),
            90,
        )
        today = date.fromisoformat(loaded["kpis.json"]["period"]["end"])
        seasonal_titles = " ".join(
            a["title"] for a in loaded["actions.json"]["actions"] if a["type"] == "seasonal_prep"
        )
        claimed = [
            (
                date.fromisoformat(a["evidence"]["start_date"]),
                date.fromisoformat(a["evidence"]["end_date"]),
            )
            for a in loaded["actions.json"]["actions"]
            if a["type"] == "seasonal_prep"
        ]
        upcoming = loaded["kpis.json"].get("upcoming") or {}
        unclaimed = []
        for e in upcoming.get("events", []):
            days = (date.fromisoformat(e["start_date"]) - today).days
            ready = e.get("ready_spend_share_pct", 100)
            if not (0 <= days <= lead and ready < 5):
                continue
            start = date.fromisoformat(e["start_date"])
            end = date.fromisoformat(e["end_date"])
            # Calendar windows nest: Eid Al Fitr sits inside Ramadan and Eid
            # season. An action on the outer window already covers the inner
            # one, so only an event covered by nothing is a miss.
            covered = e["event"] in seasonal_titles or any(
                start <= c_end and end >= c_start for c_start, c_end in claimed
            )
            if not covered:
                unclaimed.append(f"{e['event']} ({days} days out, {ready}% ready)")
        check(
            not unclaimed,
            f"inside the {lead} day lead window and raising no action: "
            f"{', '.join(unclaimed)}",
        )
        # And the promise is only kept if something was raised at all.
        near = [
            e
            for e in upcoming.get("events", [])
            if 0 <= (date.fromisoformat(e["start_date"]) - today).days <= lead
            and e.get("ready_spend_share_pct", 100) < 5
        ]
        if near:
            check(
                bool(claimed),
                f"{len(near)} unready events sit inside the {lead} day lead window "
                f"and the plan raises no seasonal action at all",
            )

    # R3.2 An action with no AED figure must carry zeros, sit outside every
    # total, and say in its own words that nothing is estimated.
    if "actions.json" in loaded:
        acts = loaded["actions.json"]
        t = acts["totals"]
        priced = [a for a in acts["actions"] if a["impact_estimated"]]
        unpriced = [a for a in acts["actions"] if not a["impact_estimated"]]
        check(
            t["priced_count"] == len(priced) and t["unpriced_count"] == len(unpriced),
            f"totals say {t['priced_count']} priced and {t['unpriced_count']} unpriced, "
            f"the list has {len(priced)} and {len(unpriced)}",
        )
        check(
            t["count"] == len(acts["actions"]),
            "totals.count does not match the number of actions",
        )
        for a in unpriced:
            for k in ("impact_point_aed", "impact_low_aed", "impact_high_aed", "impact_revenue_aed"):
                check(a[k] == 0, f"{a['id']} is unpriced but {k} is {a[k]}")
            check(
                a["margin_pct"] is None,
                f"{a['id']} is unpriced but still reports a margin percentage",
            )
            check(
                "No AED figure is attached" in a["reason"],
                f"{a['id']} carries no estimate but does not say so: {a['reason']!r}",
            )
        for key, pick in (
            ("impact_low_aed", "impact_low_aed"),
            ("impact_high_aed", "impact_high_aed"),
            ("impact_point_aed", "impact_point_aed"),
        ):
            want = round(sum(a[pick] for a in priced), 2)
            check(
                abs(t[key] - want) < 0.05,
                f"totals.{key} is {t[key]}, the priced actions sum to {want}",
            )
        # Priced actions rank above unpriced ones, and each group is ordered.
        ranks = [a["rank"] for a in acts["actions"]]
        check(ranks == sorted(ranks), "actions are not listed in rank order")
        first_unpriced = next(
            (a["rank"] for a in acts["actions"] if not a["impact_estimated"]), None
        )
        if first_unpriced is not None:
            check(
                all(a["rank"] < first_unpriced for a in priced),
                "a priced action is ranked below an unpriced one",
            )

    # R3.3 The headline must count the actions its range actually covers.
    if "kpis.json" in loaded and "actions.json" in loaded:
        head = loaded["kpis.json"]["headline"]
        t = loaded["actions.json"]["totals"]
        check(
            f"{t['priced_count']} actions could be worth" in head,
            f"headline does not quote the priced count {t['priced_count']}: {head!r}",
        )
        if t["unpriced_count"]:
            check(
                "no AED figure" in head,
                f"headline hides {t['unpriced_count']} unpriced actions: {head!r}",
            )

    # R3.4 The ledger must not score a forecast it cannot measure.
    if "ledger.json" in loaded:
        led = loaded["ledger.json"]
        rows = led["actions"]
        scored = [r for r in rows if r["status"] == "measured"]
        unscored = [r for r in rows if r["status"] != "measured"]
        for r in unscored:
            check(
                r["measured_impact_aed"] is None
                and r["error_pct"] is None
                and r["within_band"] is None,
                f"{r['action_id']} is not measured but still carries a score",
            )
            check(
                bool(r.get("note")),
                f"{r['action_id']} is unscored with no reason given",
            )
        for r in scored:
            check(
                r["measured_impact_aed"] is not None and r["within_band"] is not None,
                f"{r['action_id']} is marked measured but has no measurement",
            )
        s = led["summary"]
        check(
            s["logged_count"] == len(rows)
            and s["measured_count"] == len(scored)
            and s["unmeasured_count"] == len(unscored),
            "ledger summary counts do not match its rows",
        )
        check(
            abs(s["total_measured_aed"] - round(sum(r["measured_impact_aed"] for r in scored), 2)) < 0.05,
            "ledger total_measured_aed includes rows that were never measured",
        )
        for h in led["hit_rate_by_type"]:
            done = [r for r in rows if r["type"] == h["type"] and r["status"] == "measured"]
            check(
                h["measured"] == len(done),
                f"{h['type']} reports {h['measured']} measured, the ledger has {len(done)}",
            )
            if not done:
                check(
                    h["hits"] == 0 and h["median_error_pct"] is None,
                    f"{h['type']} has nothing measured but still reports an error",
                )

    # R3.5 A seasonal forecast must not be scored as a hit while the rest of
    # the site calls the same effect noise.
    if "ledger.json" in loaded and "kpis.json" in loaded:
        claimable = (loaded["kpis.json"].get("upcoming") or {}).get("impact_claimable")
        if claimable is False:
            for r in loaded["ledger.json"]["actions"]:
                check(
                    not (r["type"] == "seasonal_prep" and r["within_band"] is True),
                    f"{r['action_id']} scores a seasonal forecast as a hit while the "
                    f"occasion advantage is reported as noise",
                )

    # R3.6 A driver action must clear the model's own noise floor.
    if "actions.json" in loaded and "drivers.json" in loaded:
        mae = loaded["drivers.json"]["model"]["mae"]
        floor = mae * 0.10
        for a in loaded["actions.json"]["actions"]:
            if a["type"] != "new_creative_from_driver":
                continue
            lift = a["evidence"].get("applied_lift")
            check(
                lift is not None and lift >= floor - 1e-9,
                f"{a['id']} rests on a lift of {lift} against a holdout MAE of "
                f"{mae}, which the model cannot resolve",
            )

    # R3.7 The README must not quote figures the pipeline no longer produces.
    readme = ROOT / "README.md"
    if readme.exists() and "actions.json" in loaded:
        text = readme.read_text(encoding="utf-8")
        acts = loaded["actions.json"]["actions"]
        shift = next((a for a in acts if a["type"] == "shift_budget"), None)
        if shift:
            moved = int(round(shift["evidence"]["moved_aed"]))
            check(
                f"AED {moved:,}" in text or f"AED {moved}" in text,
                f"README quotes a budget move the pipeline does not produce; "
                f"the top shift moves AED {moved:,}",
            )
        for stale in ("eleven ranked actions", "AED 855"):
            check(stale not in text, f"README still says {stale!r}")
        check(
            "UAE Astronomy Centre estimates" not in text,
            "README still cites the old calendar source row",
        )

    # --- round 3 leftovers -------------------------------------------------

    # L1 A budget shift names where the money comes from as well as where it
    # goes, and neither name is a raw id.
    if "actions.json" in loaded:
        for a in loaded["actions.json"]["actions"]:
            if a["type"] != "shift_budget":
                continue
            check(
                " from " in a["title"] and " to " in a["title"],
                f"{a['id']} does not name both ad sets: {a['title']!r}",
            )
            src = (a["evidence"].get("source") or {}).get("adset_name", "")
            tgt = (a["evidence"].get("target") or {}).get("adset_name", "")
            check(
                bool(src) and bool(tgt),
                f"{a['id']} evidence does not name both ad sets",
            )
            for name in (src, tgt):
                if name:
                    head = name.split(",")[0]
                    check(
                        head in a["title"],
                        f"{a['id']} title does not carry {head!r}: {a['title']!r}",
                    )
            check(
                not re.search(r"set_\d{3}_\d", a["title"]),
                f"{a['id']} shows a raw ad set id: {a['title']!r}",
            )
            # Long enough to fit two ad set names, short enough to stay on two
            # lines on a phone. 90 characters is the ceiling that holds.
            check(
                len(a["title"]) <= 90,
                f"{a['id']} title is {len(a['title'])} characters, too long for a "
                f"narrow screen: {a['title']!r}",
            )
            # A campaign shared by both ad sets is written once, not twice.
            for part in set(re.findall(r", ([A-Z][A-Za-z ]+)", a["title"])):
                check(
                    a["title"].count(f", {part}") == 1,
                    f"{a['id']} repeats the campaign {part!r}: {a['title']!r}",
                )

    # L2 The Ramadan paragraph on the Overview must say it once. The card
    # supplies the lead sentence, so the reason must not repeat it.
    if "kpis.json" in loaded:
        up = loaded["kpis.json"].get("upcoming") or {}
        reason = up.get("no_claim_reason") or ""
        if reason:
            check(
                "no AED figure is attached" not in reason.lower(),
                f"the upcoming reason repeats the card's own sentence: {reason!r}",
            )

    # L4 The gap grid must publish the rule that decides which gaps act, and
    # the rule must match what the action list actually did.
    if "gaps.json" in loaded and "actions.json" in loaded:
        g = loaded["gaps.json"]
        for key in ("action_rule", "max_gap_actions", "min_action_aed"):
            check(key in g, f"gaps.json is missing '{key}'")
        raised = [a for a in loaded["actions.json"]["actions"] if a["type"] == "close_market_gap"]
        marked = [c for c in g["grid"] if c["label"] == "gap"]
        check(
            len(raised) <= g["max_gap_actions"],
            f"{len(raised)} gap actions were raised against a cap of "
            f"{g['max_gap_actions']}",
        )
        check(
            str(g["max_gap_actions"]) in g["action_rule"]
            and str(g["min_action_aed"]) in g["action_rule"],
            f"the published rule does not quote its own numbers: {g['action_rule']!r}",
        )
        if len(marked) > len(raised):
            check(
                str(len(marked)) in g["action_rule"],
                f"{len(marked)} cells are marked Gap and only {len(raised)} act, "
                f"but the rule does not say so: {g['action_rule']!r}",
            )
        # The cells that did act must be the strongest by brand ROAS.
        ranked = sorted(marked, key=lambda c: -(c.get("roas_vs_account") or 0))
        won = {
            (a["evidence"]["cell"]["offer_type"], a["evidence"]["cell"]["language"])
            for a in raised
        }
        for c in ranked[: len(raised)]:
            key = (c["offer_type"], c["language"])
            check(
                key in won,
                f"{key} is a stronger gap than one that acted, but raised nothing",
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
