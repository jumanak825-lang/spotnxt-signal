"""
generate_data.py: builds the simulated brand dataset, the simulated competitor
set and the real UAE retail calendar for Spotnxt Signal.

Everything about "Demo Brand (simulated)" is synthetic. The calendar dates are
real and carry source links. Seed is fixed at 42 so the demo is identical on
every run.

Outputs (data/simulated/):
  ads_daily.csv        one row per ad per day, Meta Insights column shape
  creatives.csv        one row per ad, tagger output shape
  competitor_ads.csv   150 simulated competitor ad snapshots
  calendar.csv         real UAE retail and religious calendar with sources
"""

from __future__ import annotations

import os
from datetime import date, timedelta

import numpy as np
import pandas as pd

SEED = 42
START = date(2026, 6, 1)
END = date(2026, 12, 13)
SNAPSHOT = date(2026, 12, 14)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT_DIR = os.path.join(ROOT, "data", "simulated")

TARGET_MONTHLY_SPEND_AED = 50_000.0
GROSS_MARGIN = 0.50

# ---------------------------------------------------------------------------
# Effect sizes. These are the planted patterns. Kept moderate on purpose: the
# point is that the model recovers a true signal from noise, not that the data
# is obviously rigged. ROAS multiplier for a cell is ctr * cvr / cpm.
# ---------------------------------------------------------------------------

FORMAT_EFFECT = {
    # format:       (ctr, cvr, cpm)
    "ugc_video": (1.09, 1.03, 0.99),
    "video": (1.04, 1.01, 0.995),
    "carousel": (1.02, 1.02, 1.00),
    "image": (0.98, 1.00, 1.01),
}

LANGUAGE_EFFECT = {
    "ar": (1.04, 1.01, 0.995),
    "bilingual": (1.03, 1.01, 0.995),
    "en": (1.00, 1.00, 1.00),
}

HOOK_EFFECT = {
    "occasion": (1.03, 1.02, 1.00),
    "social_proof": (1.03, 1.02, 1.00),
    "problem": (1.01, 1.00, 1.00),
    "product_demo": (1.00, 1.00, 1.00),
    "offer": (1.03, 0.99, 1.00),
    "founder": (1.01, 1.01, 1.00),
}

AUDIENCE_EFFECT = {
    "retargeting": (1.28, 1.85, 1.16),
    "lookalike": (1.05, 1.26, 1.03),
    "interest": (1.00, 1.00, 1.00),
    "broad": (0.95, 0.94, 0.90),
}

PLACEMENT_EFFECT = {
    "reels": (1.05, 0.97, 0.94),
    "stories": (0.97, 0.96, 0.92),
    "feed": (1.00, 1.00, 1.00),
}

# Hook rate (video_3s_views / impressions) by placement. Planted pattern 5.
PLACEMENT_HOOK_RATE = {"reels": 0.345, "feed": 0.255, "stories": 0.225}

MODEL_SHOWN_EFFECT = {"yes": (1.03, 1.02, 1.00), "no": (1.00, 1.00, 1.00)}

# A gift alongside a modest discount converts like a much deeper cut.
GIFT_CVR_BONUS = 1.14

# Discount coefficients. CTR rises ~15% at 40% off versus no discount, while
# the realised AOV falls faster, so deep discounts do not pay for themselves.
DISCOUNT_CTR_COEF = 0.0040
DISCOUNT_CVR_COEF = 0.0070
DISCOUNT_AOV_COEF = 0.0082

BASE_CTR = 0.0115
BASE_CVR = 0.0196
BASE_CPM = 30.0
BASE_AOV = 340.0


def seasonality(d: date) -> float:
    """Spend and conversion lift from the UAE retail calendar."""
    lift = 1.0
    # White Friday, the retailer led window around Black Friday 27 Nov 2026.
    if date(2026, 11, 26) <= d <= date(2026, 11, 30):
        lift *= 1.34
    # Eid Al Etihad, UAE National Day: 2 and 3 December 2026.
    if date(2026, 12, 2) <= d <= date(2026, 12, 3):
        lift *= 1.22
    # Dubai Shopping Festival opens 4 Dec 2026.
    if d >= date(2026, 12, 4):
        lift *= 1.18
    # Quiet Dubai summer.
    if date(2026, 7, 1) <= d <= date(2026, 8, 20):
        lift *= 0.88
    return lift


def build_ad_plan(rng: np.random.Generator) -> pd.DataFrame:
    """6 campaigns, 18 ad sets, 60 ads with controlled creative mix."""

    # Short names on purpose. An ad set label is audience, age band and
    # campaign, and a budget shift action names two of them in one title, so
    # a long campaign name pushes that title onto three lines on a phone.
    campaigns = [
        ("cmp_001", "Always on", "conversions"),
        ("cmp_002", "Occasion", "conversions"),
        ("cmp_003", "Creator UGC", "conversions"),
        ("cmp_004", "Offers", "conversions"),
        ("cmp_005", "Winback", "conversions"),
        ("cmp_006", "Seasonal", "conversions"),
    ]

    # Three ad sets per campaign: (audience_type, age_band, placement).
    adset_plan = {
        "cmp_001": [
            ("broad", "18-24", "reels"),
            ("interest", "25-34", "feed"),
            ("interest", "35-44", "feed"),
        ],
        "cmp_002": [
            ("interest", "25-34", "reels"),
            ("interest", "35-44", "feed"),
            ("broad", "25-34", "stories"),
        ],
        "cmp_003": [
            ("interest", "18-24", "reels"),
            ("interest", "25-34", "reels"),
            ("broad", "25-34", "feed"),
        ],
        "cmp_004": [
            ("interest", "25-34", "feed"),
            ("broad", "35-44", "feed"),
            ("interest", "45-54", "feed"),
        ],
        "cmp_005": [
            ("retargeting", "25-34", "feed"),
            ("retargeting", "35-44", "stories"),
            ("lookalike", "25-34", "reels"),
        ],
        "cmp_006": [
            ("interest", "25-34", "reels"),
            ("lookalike", "35-44", "feed"),
            ("broad", "25-34", "feed"),
        ],
    }

    adsets = []
    for cid, cname, obj in campaigns:
        for i, (aud, age, plc) in enumerate(adset_plan[cid], start=1):
            adsets.append(
                {
                    "campaign_id": cid,
                    # Carried through so the app can name an ad set the way a
                    # media buyer would, rather than printing set_003_3.
                    "campaign_name": cname,
                    "adset_id": f"{cid.replace('cmp', 'set')}_{i}",
                    "adset_name": f"{aud.replace('_', ' ').title()} {age}, {cname}",
                    "objective": obj,
                    "audience_type": aud,
                    "age_band": age,
                    "placement": plc,
                }
            )
    adsets = pd.DataFrame(adsets)

    # group: controls which planted pattern an ad belongs to.
    #   a_image_core     English studio image workhorses
    #   a_image_fatigued English studio image, run long and hard: the waste
    #   b_mixed          English and bilingual video and carousel
    #   c_ar_ugc         Arabic or bilingual UGC video, occasion hook, underfunded
    #   d_lower_funnel   retargeting and purchaser lookalike, underfunded
    #   e_offer          promotion led, includes the deep discount group
    groups = (
        [("a_image_core", 11)]
        + [("a_image_fatigued", 7)]
        + [("b_mixed", 14)]
        + [("c_ar_ugc", 10)]
        + [("d_lower_funnel", 9)]
        + [("e_offer", 9)]
    )

    rows = []
    n = 0
    for group, count in groups:
        for _ in range(count):
            n += 1
            rows.append({"ad_id": f"ad_{n:03d}", "group": group})
    plan = pd.DataFrame(rows)

    # Assign each ad to an ad set that suits its group.
    pros_sets = adsets[adsets.audience_type.isin(["broad", "interest"])]
    lower_sets = adsets[adsets.audience_type.isin(["retargeting", "lookalike"])]
    ugc_sets = adsets[adsets.campaign_id.isin(["cmp_002", "cmp_003"])]
    offer_sets = adsets[adsets.campaign_id == "cmp_004"]

    # Round-robin within each pool, so every ad set ends up with at least one
    # ad and no ad set is left empty by chance.
    cursors: dict[str, int] = {}
    assigned = []
    for _, r in plan.iterrows():
        if r.group == "d_lower_funnel":
            pool, key = lower_sets, "lower"
        elif r.group == "c_ar_ugc":
            pool, key = ugc_sets, "ugc"
        elif r.group == "e_offer":
            pool, key = offer_sets, "offer"
        elif r.group.startswith("a_image"):
            pool, key = pros_sets[pros_sets.placement == "feed"], "feed"
        else:
            pool, key = pros_sets, "pros"
        i = cursors.get(key, 0)
        cursors[key] = i + 1
        assigned.append(pool.iloc[i % len(pool)].to_dict())
    plan = pd.concat(
        [plan.reset_index(drop=True), pd.DataFrame(assigned).reset_index(drop=True)],
        axis=1,
    )

    # Creative attributes per group.
    def creative_for(group: str) -> dict:
        if group == "a_image_fatigued":
            # Planted pattern 2: these are the English studio-image ads that
            # run too long and end up below breakeven.
            return {
                "format": "image",
                "language": "en",
                "hook_type": rng.choice(["product_demo", "offer"]),
                "model_shown": "yes",
            }
        if group.startswith("a_image"):
            return {
                "format": "image",
                "language": rng.choice(["en", "en", "en", "bilingual"]),
                "hook_type": rng.choice(["product_demo", "offer", "problem"]),
                "model_shown": "yes",
            }
        if group == "b_mixed":
            return {
                "format": rng.choice(["video", "carousel", "carousel", "image"]),
                "language": rng.choice(["en", "en", "bilingual"]),
                "hook_type": rng.choice(
                    ["product_demo", "social_proof", "problem", "founder"]
                ),
                "model_shown": rng.choice(["yes", "yes", "no"]),
            }
        if group == "c_ar_ugc":
            return {
                "format": "ugc_video",
                "language": rng.choice(["ar", "ar", "bilingual"]),
                "hook_type": "occasion",
                "model_shown": "yes",
            }
        if group == "d_lower_funnel":
            return {
                "format": rng.choice(["carousel", "video", "image"]),
                "language": rng.choice(["en", "bilingual", "ar"]),
                "hook_type": rng.choice(["offer", "social_proof", "product_demo"]),
                "model_shown": rng.choice(["yes", "no"]),
            }
        return {
            "format": rng.choice(["image", "image", "carousel", "video"]),
            "language": rng.choice(["en", "bilingual", "ar"]),
            "hook_type": "offer",
            "model_shown": rng.choice(["yes", "no"]),
        }

    plan = pd.concat(
        [plan, pd.DataFrame([creative_for(g) for g in plan.group])], axis=1
    )

    # Offers. The deep discount cohort sits in e_offer.
    offer_types, discounts = [], []
    deep_quota = 5
    for _, r in plan.iterrows():
        if r.group == "e_offer":
            if deep_quota > 0:
                deep_quota -= 1
                offer_types.append("percent_off")
                discounts.append(int(rng.choice([35, 35, 40, 40, 45])))
            else:
                offer_types.append(rng.choice(["gift", "bundle"]))
                discounts.append(int(rng.choice([15, 20])))
        elif r.group == "d_lower_funnel":
            offer_types.append(rng.choice(["percent_off", "free_shipping", "bnpl"]))
            discounts.append(int(rng.choice([0, 10, 15, 20])))
        elif r.group == "c_ar_ugc":
            offer_types.append(rng.choice(["none", "bundle", "gift"]))
            discounts.append(int(rng.choice([0, 0, 15])))
        else:
            offer_types.append(
                rng.choice(["none", "percent_off", "free_shipping", "gift"])
            )
            discounts.append(int(rng.choice([0, 10, 15, 20, 25, 30])))
    plan["offer_type"] = offer_types
    plan["discount_pct"] = discounts
    plan.loc[plan.offer_type.isin(["none", "free_shipping", "bnpl"]), "discount_pct"] = 0
    gift = plan.offer_type == "gift"
    plan.loc[gift, "discount_pct"] = rng.choice([15, 20], size=int(gift.sum()))

    # Occasion tags follow when the ad was live.
    # Flight windows: start day index and length, in days from START.
    total_days = (END - START).days + 1
    # (start window, length window, share that is still live on the last day).
    # The share matters: if too few ads run to the end, the recent window stops
    # representing the account and every rate computed on it gets noisy.
    flight = {
        "a_image_fatigued": ((0, 35), (120, 170), 1.00),
        "a_image_core": ((0, 120), (45, 140), 0.38),
        "b_mixed": ((0, 150), (40, 130), 0.38),
        "c_ar_ugc": ((40, 150), (40, 110), 0.55),
        "d_lower_funnel": ((10, 130), (55, 150), 0.55),
        "e_offer": ((120, 170), (25, 70), 0.70),
    }
    seen: dict[str, int] = {}
    starts, lengths = [], []
    for _, r in plan.iterrows():
        (s_lo, s_hi), (l_lo, l_hi), to_end_share = flight[r.group]
        idx = seen.get(r.group, 0)
        seen[r.group] = idx + 1
        group_n = int((plan.group == r.group).sum())
        runs_to_end = idx < round(to_end_share * group_n)
        if runs_to_end:
            # Live on the last day, so cap the start so it has real history.
            s = int(rng.integers(s_lo, min(s_hi, total_days - 30)))
            ln = total_days - s
        else:
            s = int(rng.integers(s_lo, s_hi))
            ln = int(rng.integers(l_lo, l_hi))
            ln = min(ln, total_days - s - 16)  # ends before the recent window
        starts.append(s)
        lengths.append(max(min(ln, total_days - s), 10))
    plan["start_day"] = starts
    plan["run_days"] = lengths
    plan["first_seen"] = [START + timedelta(days=int(s)) for s in plan.start_day]

    def occasion_for(row) -> str:
        mid = START + timedelta(days=int(row.start_day + row.run_days / 2))
        if row.group == "c_ar_ugc" and mid >= date(2026, 11, 1):
            return str(rng.choice(["national_day", "white_friday", "dsf"]))
        if mid >= date(2026, 12, 4):
            return "dsf"
        if date(2026, 11, 24) <= mid <= date(2026, 12, 4):
            return str(rng.choice(["white_friday", "national_day"]))
        if row.group == "c_ar_ugc":
            return str(rng.choice(["none", "eid", "none"]))
        return "none"

    plan["occasion"] = [occasion_for(r) for _, r in plan.iterrows()]

    # Daily budget weight. c_ar_ugc and d_lower_funnel are deliberately
    # underfunded: that is planted patterns 3 and 4.
    weight_by_group = {
        "a_image_core": 1.00,
        "a_image_fatigued": 0.52,
        "b_mixed": 1.05,
        "c_ar_ugc": 0.42,
        "d_lower_funnel": 0.50,
        "e_offer": 1.15,
    }
    plan["budget_weight"] = [
        weight_by_group[g] * float(rng.uniform(0.7, 1.3)) for g in plan.group
    ]

    # Fatigue: decay per unit of cumulative frequency, and the audience size
    # that decides how fast frequency climbs.
    k, aud_size = [], []
    for _, r in plan.iterrows():
        if r.group == "a_image_fatigued":
            k.append(float(rng.uniform(0.130, 0.170)))
            aud_size.append(int(rng.integers(34_000, 56_000)))
        else:
            k.append(float(rng.uniform(0.030, 0.085)))
            aud_size.append(int(rng.integers(120_000, 700_000)))
    plan["fatigue_k"] = k
    plan["audience_size"] = aud_size

    # Per ad quality noise so the model has something to be wrong about.
    plan["quality"] = rng.normal(1.0, 0.085, len(plan)).clip(0.78, 1.26)
    plan["aov_base"] = rng.uniform(285, 415, len(plan))

    return plan.merge(
        adsets[["adset_id", "campaign_id", "campaign_name", "adset_name", "objective", "audience_type", "age_band", "placement"]].drop_duplicates(
            "adset_id"
        ),
        on=["adset_id", "campaign_id", "campaign_name", "adset_name", "objective", "audience_type", "age_band", "placement"],
        how="left",
    )


def plan_spend(plan: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """Pass one: daily spend per ad, scaled so monthly spend hits the target.

    Spend has to be settled before the performance model runs, because the
    fatigue curve depends on cumulative impressions, which depend on spend.
    """
    recs = []
    for _, ad in plan.iterrows():
        for i in range(int(ad.run_days)):
            d_date = START + timedelta(days=int(ad.start_day) + i)
            if d_date > END:
                break
            season = seasonality(d_date)
            dow = 1.0 + 0.07 * np.sin(2 * np.pi * (d_date.weekday() / 7.0))
            recs.append(
                (
                    ad.ad_id,
                    d_date,
                    ad.budget_weight * 26.0 * season * dow * float(rng.uniform(0.80, 1.20)),
                    season,
                )
            )
    sp = pd.DataFrame(recs, columns=["ad_id", "date", "spend_raw", "season"])
    months = ((END - START).days + 1) / 30.44
    factor = TARGET_MONTHLY_SPEND_AED * months / sp.spend_raw.sum()
    sp["spend_aed"] = sp.spend_raw * factor
    return sp[sp.spend_aed >= 5.0].reset_index(drop=True)


def simulate_daily(
    plan: pd.DataFrame, spend_plan: pd.DataFrame, rng: np.random.Generator
) -> pd.DataFrame:
    rows = []
    by_ad = {k: v.sort_values("date") for k, v in spend_plan.groupby("ad_id")}
    for _, ad in plan.iterrows():
        cum_impr = 0.0
        prev_reach = 0.0
        aud = float(ad.audience_size)

        f_ctr, f_cvr, f_cpm = FORMAT_EFFECT[ad["format"]]
        l_ctr, l_cvr, l_cpm = LANGUAGE_EFFECT[ad["language"]]
        h_ctr, h_cvr, _ = HOOK_EFFECT[ad["hook_type"]]
        a_ctr, a_cvr, a_cpm = AUDIENCE_EFFECT[ad["audience_type"]]
        p_ctr, p_cvr, p_cpm = PLACEMENT_EFFECT[ad["placement"]]
        m_ctr, m_cvr, _ = MODEL_SHOWN_EFFECT[ad["model_shown"]]

        d = float(ad["discount_pct"])
        d_ctr = 1.0 + DISCOUNT_CTR_COEF * d
        d_cvr = 1.0 + DISCOUNT_CVR_COEF * d
        aov_mult = 1.0 - DISCOUNT_AOV_COEF * d
        if ad["offer_type"] == "gift":
            d_cvr *= GIFT_CVR_BONUS
        if ad["offer_type"] == "free_shipping":
            d_cvr *= 1.05
            aov_mult *= 0.98
        if ad["offer_type"] == "bundle":
            d_cvr *= 1.04
            aov_mult *= 1.06

        ctr_mult = f_ctr * l_ctr * h_ctr * a_ctr * p_ctr * m_ctr * d_ctr * ad.quality
        cvr_mult = f_cvr * l_cvr * h_cvr * a_cvr * p_cvr * m_cvr * d_cvr * ad.quality
        cpm_mult = f_cpm * l_cpm * a_cpm * p_cpm

        is_video = ad["format"] in ("video", "ugc_video")
        hook_rate_base = PLACEMENT_HOOK_RATE[ad["placement"]] if is_video else 0.0

        if ad.ad_id not in by_ad:
            continue
        for _, day in by_ad[ad.ad_id].iterrows():
            d_date = day.date.date() if hasattr(day.date, "date") else day.date
            season = float(day.season)
            spend = float(day.spend_aed)

            cpm = BASE_CPM * cpm_mult * season**0.45 * float(rng.uniform(0.90, 1.10))
            cpm = float(np.clip(cpm, 15.0, 45.0))
            impressions = spend / cpm * 1000.0

            x = cum_impr / aud  # cumulative frequency pressure
            fatigue = float(np.exp(-ad.fatigue_k * x))

            ctr = BASE_CTR * ctr_mult * fatigue * float(rng.uniform(0.90, 1.10))
            ctr = float(np.clip(ctr, 0.006, 0.025))
            link_clicks = int(rng.poisson(impressions * ctr))
            clicks = link_clicks + int(rng.poisson(max(link_clicks, 1) * 0.40))

            cvr = BASE_CVR * cvr_mult * season**0.55 * float(rng.uniform(0.93, 1.07))
            cvr = float(np.clip(cvr, 0.010, 0.040))
            purchases = int(rng.poisson(link_clicks * cvr))

            aov = ad.aov_base * aov_mult * float(rng.uniform(0.92, 1.08))
            aov = float(np.clip(aov, 250.0, 450.0))
            # Order values vary per order, so revenue is not purchases times a
            # single flat AOV.
            revenue = (
                float(np.sum(rng.normal(aov, aov * 0.18, purchases).clip(60.0, None)))
                if purchases
                else 0.0
            )

            add_to_cart = int(rng.poisson(max(link_clicks * cvr, 0.0) * 3.4))

            if is_video:
                v3 = int(rng.poisson(impressions * hook_rate_base * float(rng.uniform(0.90, 1.10))))
                thruplays = int(rng.poisson(max(v3, 0) * float(rng.uniform(0.22, 0.38))))
            else:
                v3 = 0
                thruplays = 0

            cum_impr += impressions
            reach_total = aud * (1.0 - np.exp(-cum_impr / aud))
            day_reach = max(reach_total - prev_reach, impressions * 0.12)
            prev_reach = reach_total
            lifetime_freq = cum_impr / max(reach_total, 1.0)

            new_cust_share = {
                "retargeting": 0.28,
                "lookalike": 0.72,
                "interest": 0.80,
                "broad": 0.86,
            }[ad["audience_type"]]
            new_customers = int(rng.binomial(purchases, new_cust_share)) if purchases else 0

            rows.append(
                {
                    "date": d_date.isoformat(),
                    "campaign_id": ad.campaign_id,
                    "adset_id": ad.adset_id,
                    "ad_id": ad.ad_id,
                    "objective": ad.objective,
                    "audience_type": ad.audience_type,
                    "age_band": ad.age_band,
                    "placement": ad.placement,
                    "spend_aed": round(spend, 2),
                    "impressions": int(round(impressions)),
                    "reach": int(round(day_reach)),
                    "frequency": round(lifetime_freq, 3),
                    "clicks": clicks,
                    "link_clicks": link_clicks,
                    "video_3s_views": v3,
                    "thruplays": thruplays,
                    "add_to_cart": add_to_cart,
                    "purchases": purchases,
                    "revenue_aed": round(revenue, 2),
                    "new_customers": new_customers,
                }
            )

    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Ad copy. Written out, not generated, so the demo reads like a real account.
# ---------------------------------------------------------------------------

COPY_BANK = {
    "en": [
        ("Everyday abayas, made for Dubai heat", "Breathable crepe, full coverage, no cling. Free returns within 14 days."),
        ("The abaya you can wear to work and dinner", "Structured shoulders, soft drape, machine washable. Sizes XS to 3XL."),
        ("Modest dresses that hold their shape", "Lined, opaque, wrinkle resistant. Delivered across the UAE in 2 days."),
        ("Three fits, one fabric you will not want to take off", "Straight, A line and kimono cuts in our signature matte crepe."),
        ("Your Eid outfit, sorted early", "Limited colour run. Reserve your size before it sells through."),
        ("Built for long days", "Sweat resistant lining and a hem that stays straight from 8am to midnight."),
    ],
    "ar": [
        ("عباية يومية مصممة لحرارة دبي", "قماش كريب يسمح بمرور الهواء، تغطية كاملة، لا يلتصق بالجسم. إرجاع مجاني خلال ١٤ يوماً."),
        ("إطلالة واحدة تناسب العمل والمناسبات", "أكتاف مدروسة وانسدال ناعم، وقابلة للغسل في الغسالة. المقاسات من XS إلى 3XL."),
        ("فساتين محتشمة تحافظ على شكلها", "مبطنة وغير شفافة ومقاومة للتجاعيد. التوصيل خلال يومين داخل الإمارات."),
        ("جهزي إطلالة العيد من الآن", "كمية محدودة من الألوان الجديدة. احجزي مقاسك قبل نفاد الكمية."),
        ("ثلاث قصات بخامة واحدة لن ترغبي بخلعها", "قصة مستقيمة وقصة A وقصة كيمونو من خامة الكريب المطفية."),
    ],
    "bilingual": [
        ("Everyday abayas, made for Dubai heat | عباية يومية لحرارة دبي", "Breathable crepe, full coverage. قماش كريب يسمح بمرور الهواء وتغطية كاملة."),
        ("Your Eid outfit, sorted early | جهزي إطلالة العيد", "Limited colour run. كمية محدودة، احجزي مقاسك الآن."),
        ("Work to dinner in one abaya | من العمل إلى العشاء", "Structured shoulders, soft drape. أكتاف مدروسة وانسدال ناعم."),
        ("Two day UAE delivery | التوصيل خلال يومين", "Order before 4pm. اطلبي قبل الرابعة عصراً للتوصيل السريع."),
    ],
}

CTA_BY_OFFER = {
    "none": "Shop now",
    "percent_off": "Shop the sale",
    "bundle": "Shop the bundle",
    "free_shipping": "Shop now",
    "gift": "Claim the gift",
    "bnpl": "Pay in 4",
}

OFFER_SUFFIX = {
    "percent_off": "{d}% off this week.",
    "bundle": "Buy 2, save on the second.",
    "free_shipping": "Free UAE delivery on every order.",
    "gift": "Free scarf with every abaya.",
    "bnpl": "Split it into 4 payments, no fees.",
    "none": "",
}

OCCASION_PREFIX = {
    "dsf": "Dubai Shopping Festival: ",
    "white_friday": "White Friday: ",
    "national_day": "Eid Al Etihad: ",
    "eid": "Eid edit: ",
    "ramadan": "Ramadan edit: ",
    "none": "",
}


def build_creatives(plan: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    rows = []
    for _, ad in plan.iterrows():
        bank = COPY_BANK[ad["language"]]
        headline, body = bank[int(rng.integers(0, len(bank)))]
        headline = OCCASION_PREFIX[ad["occasion"]] + headline
        suffix = OFFER_SUFFIX[ad["offer_type"]].format(d=int(ad["discount_pct"]))
        primary = (body + " " + suffix).strip()
        rows.append(
            {
                "ad_id": ad.ad_id,
                "format": ad["format"],
                "language": ad["language"],
                "hook_type": ad["hook_type"],
                "offer_type": ad["offer_type"],
                "discount_pct": int(ad["discount_pct"]),
                "occasion": ad["occasion"],
                "model_shown": ad["model_shown"],
                "cta": CTA_BY_OFFER[ad["offer_type"]],
                "headline": headline,
                "primary_text": primary,
                "first_seen": ad.first_seen.isoformat(),
            }
        )
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Simulated competitor set: 150 ads, 8 fictional brands.
# Planted: Ramadan bundle in Arabic video is rare. Free shipping image ads are
# crowded and long running.
# ---------------------------------------------------------------------------

# Several wordings per offer and language, so a table of long running ads
# does not print the same sentence a dozen times. Picked with the seeded rng.
COMP_HEADLINES = {
    ("free_shipping", "en"): [
        "Free delivery across the UAE",
        "Free shipping, every emirate",
        "Delivery on us, UAE wide",
        "No delivery fee on any order",
    ],
    ("free_shipping", "ar"): [
        "توصيل مجاني لجميع إمارات الدولة",
        "شحن مجاني على كل الطلبات",
        "توصيل مجاني بدون حد أدنى",
    ],
    ("free_shipping", "bilingual"): [
        "Free UAE delivery | توصيل مجاني",
        "Shipping on us | الشحن علينا",
        "No delivery fee | بدون رسوم توصيل",
    ],
    ("percent_off", "en"): [
        "Up to 50% off the season edit",
        "Mid season cut, up to 40% off",
        "The edit, now 30% off",
    ],
    ("percent_off", "ar"): [
        "خصم يصل إلى ٥٠٪ على تشكيلة الموسم",
        "تخفيضات منتصف الموسم حتى ٤٠٪",
        "خصم ٣٠٪ على التشكيلة",
    ],
    ("percent_off", "bilingual"): [
        "Season sale | تخفيضات الموسم",
        "Up to 40% off | خصم حتى ٤٠٪",
    ],
    ("bundle", "en"): [
        "Three piece abaya bundle",
        "Build a two piece set and save",
        "The everyday abaya bundle",
    ],
    ("bundle", "ar"): [
        "باقة ثلاث قطع من العبايات",
        "اختاري قطعتين ووفري",
        "باقة العباية اليومية",
    ],
    ("bundle", "bilingual"): [
        "Abaya bundle | باقة العبايات",
        "Two piece set | طقم من قطعتين",
    ],
    ("gift", "en"): [
        "Free scarf with every order",
        "A gift in every parcel",
        "Complimentary hijab with your order",
    ],
    ("gift", "ar"): [
        "شال مجاني مع كل طلب",
        "هدية مع كل طلبية",
        "حجاب مجاني مع طلبك",
    ],
    ("gift", "bilingual"): [
        "Free gift | هدية مجانية",
        "Scarf on us | شال مجاني",
    ],
    ("bnpl", "en"): [
        "Pay in 4, no interest",
        "Split it over four payments",
        "Buy now, pay in instalments",
    ],
    ("bnpl", "ar"): [
        "ادفع على ٤ دفعات بدون فوائد",
        "قسّمي طلبك على أربع دفعات",
    ],
    ("bnpl", "bilingual"): [
        "Pay in 4 | قسّمها على ٤ دفعات",
        "Instalments | تقسيط بدون فوائد",
    ],
    ("none", "en"): [
        "New season modest edit",
        "The new arrivals edit",
        "Everyday modest essentials",
    ],
    ("none", "ar"): [
        "تشكيلة محتشمة لموسم جديد",
        "وصل حديثاً",
        "أساسيات يومية محتشمة",
    ],
    ("none", "bilingual"): [
        "New edit | تشكيلة جديدة",
        "Just in | وصل حديثاً",
    ],
}


def build_competitors(rng: np.random.Generator) -> pd.DataFrame:
    brands = [f"Brand {c} (simulated)" for c in "ABCDEFGH"]
    rows = []
    n_target = 150

    # Cell plan: (offer, language, format, count, days_live_range)
    plan = [
        # Crowded and long running: free shipping image ads.
        ("free_shipping", "en", "image", 18, (34, 120)),
        ("free_shipping", "bilingual", "image", 12, (30, 98)),
        ("free_shipping", "ar", "image", 9, (28, 86)),
        ("free_shipping", "en", "carousel", 7, (22, 70)),
        # Percent off: common, medium longevity.
        ("percent_off", "en", "image", 14, (8, 48)),
        ("percent_off", "bilingual", "image", 9, (7, 40)),
        ("percent_off", "ar", "video", 7, (6, 34)),
        ("percent_off", "en", "video", 8, (6, 30)),
        ("percent_off", "en", "carousel", 6, (5, 28)),
        # Gift and bnpl: moderate.
        ("gift", "en", "image", 7, (10, 42)),
        ("gift", "bilingual", "carousel", 5, (9, 36)),
        ("bnpl", "en", "image", 6, (12, 50)),
        ("bnpl", "bilingual", "image", 4, (10, 38)),
        # Plain brand ads.
        ("none", "en", "image", 9, (6, 44)),
        ("none", "bilingual", "carousel", 6, (6, 32)),
        ("none", "ar", "ugc_video", 5, (5, 26)),
        # The gap: bundle offers in Arabic video are almost absent.
        ("bundle", "ar", "ugc_video", 2, (4, 12)),
        ("bundle", "ar", "video", 1, (5, 9)),
        ("bundle", "bilingual", "video", 2, (6, 16)),
        ("bundle", "en", "image", 8, (10, 40)),
        ("bundle", "en", "carousel", 5, (8, 30)),
    ]

    i = 0
    for offer, lang, fmt, count, (lo, hi) in plan:
        for _ in range(count):
            i += 1
            days_live = int(rng.integers(lo, hi + 1))
            start = SNAPSHOT - timedelta(days=days_live)
            brand = brands[int(rng.integers(0, len(brands)))]
            if offer == "bundle" and lang in ("ar", "bilingual"):
                occasion = "ramadan"
            elif days_live > 60:
                occasion = "none"
            else:
                occasion = str(
                    rng.choice(
                        ["none", "none", "dsf", "white_friday", "national_day"],
                    )
                )
            if fmt in ("video", "ugc_video"):
                hook = str(rng.choice(["product_demo", "social_proof", "occasion"]))
            elif offer in ("percent_off", "free_shipping", "gift", "bnpl"):
                hook = "offer"
            else:
                hook = str(rng.choice(["product_demo", "problem"]))
            bank = COMP_HEADLINES[(offer, lang)]
            headline = bank[int(rng.integers(0, len(bank)))]
            rows.append(
                {
                    "snapshot_date": SNAPSHOT.isoformat(),
                    "brand": brand,
                    "page_name": brand.replace(" (simulated)", "") + " Official",
                    "ad_library_id": f"SIM{900000000 + i}",
                    "start_date": start.isoformat(),
                    "platforms": str(
                        rng.choice(
                            [
                                "facebook,instagram",
                                "instagram",
                                "facebook,instagram,messenger",
                            ]
                        )
                    ),
                    "format": fmt,
                    "language": lang,
                    "hook_type": hook,
                    "offer_type": offer,
                    "discount_pct": int(rng.choice([30, 40, 50])) if offer == "percent_off" else 0,
                    "occasion": occasion,
                    "headline": headline,
                    "primary_text": headline
                    + ". Shop the modest edit.",
                    "landing_domain": "brand-"
                    + brand.split()[1].lower()
                    + "-simulated.example",
                    "is_active": "true",
                }
            )
    assert len(rows) == n_target, f"competitor plan sums to {len(rows)}, expected {n_target}"
    return pd.DataFrame(rows)


def build_calendar() -> pd.DataFrame:
    """The real UAE retail and religious calendar, with how each date is known.

    date_basis matters more than the date. The Gulf News article covers Dubai's
    2027 retail calendar, so it supports the 2027 festival rows and nothing
    else. It was previously cited for White Friday 2026 and Eid Al Etihad 2026,
    which it does not cover. Those two now carry their own basis:

      fixed         set in the UAE public holiday schedule, same dates yearly
      announced     published by the organiser for that edition
      moon_sighting expected, confirmed only on sighting
      estimated     no official date exists, derived from a known anchor
    """
    gulfnews = "https://gulfnews.com/business/retail/dubai-unveils-2027-retail-calendar-with-19-festivals-and-events-1.500771435"
    khaleej = "https://www.khaleejtimes.com/uae/ramadan-eid-al-fitr-eid-al-adha-2027-likely-dates"
    uae_gov = "https://u.ae/en/information-and-services/public-holidays-and-religious-affairs/public-holidays"
    rows = [
        ("Dubai Shopping Festival", "2026-12-04", "2027-01-17", "sale", gulfnews, "no",
         "announced", "Announced in Dubai's published retail calendar."),
        ("Ramadan and Eid season", "2027-02-08", "2027-03-14", "religious", khaleej, "yes",
         "moon_sighting", "Expected dates. The start depends on moon sighting."),
        ("Ramadan begins", "2027-02-08", "2027-02-08", "religious", khaleej, "yes",
         "moon_sighting", "Expected date. Depends on moon sighting."),
        ("Eid Al Fitr", "2027-03-09", "2027-03-10", "religious", khaleej, "yes",
         "moon_sighting", "Expected dates. Depend on moon sighting."),
        ("Eid Al Adha", "2027-05-13", "2027-05-23", "religious", khaleej, "yes",
         "moon_sighting", "Expected dates. Depend on moon sighting."),
        ("Dubai Summer Surprises", "2027-07-01", "2027-08-29", "festival", gulfnews, "no",
         "announced", "Announced in Dubai's published retail calendar."),
        # No official White Friday date exists: it is a retailer led window.
        # Black Friday 2026 is 27 Nov, the day after the fourth Thursday.
        ("White Friday", "2026-11-26", "2026-11-30", "sale", "", "no",
         "estimated", "Retailer led, with no official date. Estimated from Black Friday, "
                      "27 Nov 2026, which is the day after the fourth Thursday in November."),
        # National Day is fixed in the UAE public holiday schedule.
        ("Eid Al Etihad", "2026-12-02", "2026-12-03", "festival", uae_gov, "no",
         "fixed", "National Day, 2 and 3 December, fixed in the UAE public holiday "
                  "schedule."),
    ]
    return pd.DataFrame(
        rows,
        columns=["event", "start_date", "end_date", "type", "source_url",
                 "moon_sighting", "date_basis", "basis_note"],
    )


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    rng = np.random.default_rng(SEED)

    plan = build_ad_plan(rng)
    spend_plan = plan_spend(plan, np.random.default_rng(SEED + 2))
    ads = simulate_daily(plan, spend_plan, np.random.default_rng(SEED + 3))
    creatives = build_creatives(plan, rng)
    competitors = build_competitors(np.random.default_rng(SEED + 1))
    calendar = build_calendar()

    ads.to_csv(os.path.join(OUT_DIR, "ads_daily.csv"), index=False, encoding="utf-8")
    creatives.to_csv(
        os.path.join(OUT_DIR, "creatives.csv"), index=False, encoding="utf-8"
    )
    competitors.to_csv(
        os.path.join(OUT_DIR, "competitor_ads.csv"), index=False, encoding="utf-8"
    )
    calendar.to_csv(
        os.path.join(OUT_DIR, "calendar.csv"), index=False, encoding="utf-8"
    )
    plan.drop(columns=["first_seen"]).to_csv(
        os.path.join(OUT_DIR, "ad_plan.csv"), index=False, encoding="utf-8"
    )

    months = ((END - START).days + 1) / 30.44
    print(f"ads_daily.csv      {len(ads):>6} rows, {ads.ad_id.nunique()} ads, "
          f"{ads.adset_id.nunique()} ad sets, {ads.campaign_id.nunique()} campaigns")
    print(f"creatives.csv      {len(creatives):>6} rows")
    print(f"competitor_ads.csv {len(competitors):>6} rows, {competitors.brand.nunique()} brands")
    print(f"calendar.csv       {len(calendar):>6} rows")
    print(f"monthly spend      AED {ads.spend_aed.sum() / months:,.0f}")
    print(f"account ROAS       {ads.revenue_aed.sum() / ads.spend_aed.sum():.2f}x")


if __name__ == "__main__":
    main()
