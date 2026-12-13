"""
tag_creatives.py: turns ad copy into the fixed `creatives` taxonomy.

Two taggers, same output shape:

  tag_rule_based(...)  keyword and regex rules for English and Arabic. No
                       network, no key, deterministic. This is the default.
  tag_with_claude(...)  used only when ANTHROPIC_API_KEY is set. Sends the ad
                       copy to a small, fast Claude model with a strict output
                       schema, then falls back to the rules for any field the
                       model leaves blank.

The taxonomy is fixed on purpose: tags are only comparable across ads and
across brands if every ad is tagged against the same closed vocabulary.
"""

from __future__ import annotations

import json
import os
import re
from typing import Any

LANGUAGES = ["ar", "en", "bilingual"]
HOOK_TYPES = ["problem", "offer", "social_proof", "product_demo", "occasion", "founder"]
OFFER_TYPES = ["none", "percent_off", "bundle", "free_shipping", "gift", "bnpl"]
OCCASIONS = ["none", "dsf", "ramadan", "eid", "white_friday", "national_day"]
FORMATS = ["image", "video", "carousel", "ugc_video"]

TAG_FIELDS = ["language", "hook_type", "offer_type", "discount_pct", "occasion"]

# Arabic script, including the Arabic Supplement and Presentation Forms blocks.
ARABIC_RE = re.compile(r"[؀-ۿݐ-ݿﭐ-﷿ﹰ-﻿]")
LATIN_RE = re.compile(r"[A-Za-z]")

# Arabic-Indic digits, so a discount written as ٥٠٪ is read as 50.
ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")

PERCENT_RE = re.compile(r"(\d{1,2})\s*(?:%|٪|percent|per cent)", re.IGNORECASE)
UPTO_RE = re.compile(r"(?:up to|upto|حتى|يصل إلى)\s*(\d{1,2})", re.IGNORECASE)

OFFER_RULES: list[tuple[str, list[str]]] = [
    # Order matters: the first match wins, most specific first.
    ("bnpl", ["pay in 4", "pay in four", "tabby", "tamara", "instalment", "installment",
              "no interest", "بدون فوائد", "دفعات", "تقسيط"]),
    ("free_shipping", ["free shipping", "free delivery", "free uae delivery",
                       "shipping on us", "توصيل مجاني", "شحن مجاني", "التوصيل مجاني"]),
    ("gift", ["free gift", "gift with", "free scarf", "complimentary", "hadiya",
              "هدية مجانية", "هدية مع", "شال مجاني", "هدية"]),
    ("bundle", ["bundle", "buy 2", "buy two", "buy 3", "2 for", "3 for", "set of",
                "three piece", "baqa", "باقة", "عرض القطعتين", "مجموعة", "اشتري قطعتين"]),
    ("percent_off", ["% off", "٪ خصم", "خصم", "sale", "تخفيضات", "off the", "discount"]),
]

OCCASION_RULES: list[tuple[str, list[str]]] = [
    ("ramadan", ["ramadan", "ramadhan", "iftar", "suhoor", "رمضان", "إفطار", "سحور"]),
    ("eid", ["eid", "eid al fitr", "eid al adha", "العيد", "عيد الفطر", "عيد الأضحى", "عيد"]),
    ("dsf", ["dsf", "dubai shopping festival", "مهرجان دبي للتسوق"]),
    ("white_friday", ["white friday", "black friday", "الجمعة البيضاء", "الجمعة السوداء"]),
    ("national_day", ["national day", "eid al etihad", "uae national", "spirit of the union",
                      "اليوم الوطني", "عيد الاتحاد"]),
]

HOOK_RULES: list[tuple[str, list[str]]] = [
    ("social_proof", ["reviews", "5 star", "five star", "loved by", "customers rate",
                      "best seller", "bestseller", "as seen", "تقييم", "الأكثر مبيعاً",
                      "آراء العملاء"]),
    ("founder", ["our founder", "i started", "we started", "why we made", "our story",
                 "من المؤسسة", "قصتنا", "بدأنا"]),
    ("occasion", ["ramadan", "eid", "dsf", "national day", "white friday", "shopping festival",
                  "رمضان", "العيد", "اليوم الوطني", "مهرجان"]),
    ("problem", ["no cling", "sweat", "wrinkle", "see through", "see-through", "tired of",
                 "struggle", "problem", "لا يلتصق", "التجاعيد", "شفاف", "مشكلة"]),
    ("offer", ["% off", "free delivery", "free shipping", "free gift", "sale", "bundle",
               "pay in 4", "خصم", "مجاني", "تخفيضات", "باقة"]),
    ("product_demo", ["fabric", "crepe", "lined", "fit", "sizes", "machine washable",
                      "breathable", "قماش", "كريب", "مقاسات", "مبطن"]),
]


def detect_language(text: str) -> str:
    has_ar = bool(ARABIC_RE.search(text))
    has_en = bool(LATIN_RE.search(text))
    if has_ar and has_en:
        # A stray size code such as XS or 3XL does not make an Arabic ad bilingual.
        latin_run = max((len(m) for m in re.findall(r"[A-Za-z]+", text)), default=0)
        latin_words = len(re.findall(r"[A-Za-z]{3,}", text))
        return "bilingual" if latin_run >= 3 and latin_words >= 3 else "ar"
    if has_ar:
        return "ar"
    return "en"


def _first_match(text: str, rules: list[tuple[str, list[str]]], default: str) -> str:
    for label, needles in rules:
        for needle in needles:
            if needle in text:
                return label
    return default


def detect_discount(text: str) -> int:
    norm = text.translate(ARABIC_DIGITS)
    found = [int(m) for m in PERCENT_RE.findall(norm)]
    found += [int(m) for m in UPTO_RE.findall(norm)]
    valid = [v for v in found if 5 <= v <= 90]
    return max(valid) if valid else 0


def tag_rule_based(headline: str, primary_text: str, fmt: str | None = None) -> dict[str, Any]:
    """Tag one ad from its copy. Deterministic, no network."""
    raw = f"{headline} {primary_text}".strip()
    text = raw.lower()

    offer_type = _first_match(text, OFFER_RULES, "none")
    occasion = _first_match(text, OCCASION_RULES, "none")
    discount_pct = detect_discount(raw)
    if offer_type == "percent_off" and discount_pct == 0:
        # "Sale" with no number is a discount of unknown depth, not a 0% offer.
        discount_pct = 0
    if discount_pct > 0 and offer_type in ("none",):
        offer_type = "percent_off"

    hook_type = _first_match(text, HOOK_RULES, "product_demo")
    if hook_type == "product_demo" and offer_type != "none":
        # Nothing but the offer to lead on, so the offer is the hook.
        hook_type = "offer"
    if occasion != "none" and hook_type in ("offer", "product_demo"):
        hook_type = "occasion"

    return {
        "language": detect_language(raw),
        "hook_type": hook_type,
        "offer_type": offer_type,
        "discount_pct": discount_pct,
        "occasion": occasion,
    }


CLAUDE_MODEL = "claude-haiku-5-5"

TAG_SCHEMA = {
    "type": "object",
    "properties": {
        "language": {"type": "string", "enum": LANGUAGES},
        "hook_type": {"type": "string", "enum": HOOK_TYPES},
        "offer_type": {"type": "string", "enum": OFFER_TYPES},
        "discount_pct": {"type": "integer", "minimum": 0, "maximum": 90},
        "occasion": {"type": "string", "enum": OCCASIONS},
    },
    "required": TAG_FIELDS,
    "additionalProperties": False,
}

TAG_SYSTEM = (
    "You tag fashion advertising creatives for a UAE market analytics tool. "
    "Copy may be English, Arabic or both. Choose exactly one value per field "
    "from the allowed values. Rules: language is 'bilingual' only when both "
    "English and Arabic sentences appear. discount_pct is the headline "
    "percentage if one is stated, else 0. occasion is 'none' unless the copy "
    "names a season or holiday. hook_type is the opening angle of the copy, "
    "not the offer, unless the offer is the whole hook."
)


def tag_with_claude(ads: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Tag ads with a small, fast Claude model. Needs ANTHROPIC_API_KEY.

    Falls back to the rules per ad if the call fails, so a network problem
    degrades the tags rather than stopping the pipeline.
    """
    import anthropic

    client = anthropic.Anthropic()
    out = []
    for ad in ads:
        fallback = tag_rule_based(ad.get("headline", ""), ad.get("primary_text", ""))
        try:
            response = client.messages.create(
                model=CLAUDE_MODEL,
                max_tokens=512,
                output_config={
                    "effort": "low",
                    "format": {
                        "type": "json_schema",
                        "name": "creative_tags",
                        "schema": TAG_SCHEMA,
                    },
                },
                system=TAG_SYSTEM,
                messages=[
                    {
                        "role": "user",
                        "content": (
                            f"Format: {ad.get('format', 'unknown')}\n"
                            f"Headline: {ad.get('headline', '')}\n"
                            f"Primary text: {ad.get('primary_text', '')}"
                        ),
                    }
                ],
            )
            if response.stop_reason == "refusal":
                raise RuntimeError("model declined to tag this ad")
            payload = json.loads(
                next(b.text for b in response.content if b.type == "text")
            )
            tags = {k: payload.get(k, fallback[k]) for k in TAG_FIELDS}
        except Exception as exc:  # noqa: BLE001 - degrade to rules, never stop
            print(f"  tagger fell back to rules for {ad.get('ad_library_id', '?')}: {exc}")
            tags = fallback
        out.append(tags)
    return out


def tag_ads(ads: list[dict[str, Any]], use_llm: bool | None = None) -> list[dict[str, Any]]:
    """Tag a list of ads. Uses Claude only if a key is present and allowed."""
    if use_llm is None:
        use_llm = bool(os.environ.get("ANTHROPIC_API_KEY"))
    if use_llm and ads:
        print(f"  tagging {len(ads)} ads with {CLAUDE_MODEL}")
        return tag_with_claude(ads)
    print(f"  tagging {len(ads)} ads with the rule-based tagger")
    return [tag_rule_based(a.get("headline", ""), a.get("primary_text", "")) for a in ads]


if __name__ == "__main__":
    import _console

    _console.setup()
    samples = [
        ("Up to 50% off the season edit", "Shop the modest edit. 50% off this week."),
        ("توصيل مجاني لجميع إمارات الدولة", "اطلبي الآن واستمتعي بالتوصيل المجاني."),
        ("Ramadan bundle | باقة رمضان", "Buy 2 abayas and save. باقة رمضان بسعر خاص."),
        ("Everyday abayas, made for Dubai heat", "Breathable crepe, no cling, full coverage."),
        ("Free scarf with every order", "Claim the gift before stock runs out."),
    ]
    for headline, body in samples:
        print(f"{headline[:44]:<46} {tag_rule_based(headline, body)}")
