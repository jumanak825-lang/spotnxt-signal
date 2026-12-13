# CLAUDE.md: build "Spotnxt Signal"

You are building a working prototype for a Product Manager (Data) internship take-home at Spotnxt. Read `PRD.md` in this folder first: it is the product spec. This file is how to build it.

**Deadline: today. Ship a deployed, polished, honest demo over a feature-complete one.** If time runs short, cut scope in the order listed in "Cut order" at the end, never polish.

## 0. Non-negotiables

1. All brand performance data is **simulated** and labelled "Simulated data" in the header and on every chart that uses it. Never present simulated numbers as real.
2. Every AED impact figure in the UI is **computed** from the data by code. No hard-coded results.
3. The app must load the real competitor CSV (`data/real/competitor_ads.csv`) when present and fall back to the simulated set when absent. The UI shows which one is in use.
4. Design must look like a professional B2B analytics product (Section 6). No AI-template look.
5. No em dashes anywhere in UI copy, README or comments. Use commas, colons or full stops.
6. Deterministic: seed every random generator (seed 42) so the demo shows the same numbers every time.

## 1. Stack (chosen on merit)

- **Frontend:** Next.js (App Router, latest stable) + TypeScript + Tailwind CSS + shadcn/ui + shadcn charts (Recharts) + lucide-react icons + `geist` font package. Deploy on Vercel.
  Why: shadcn blocks give a production-grade dashboard skeleton in minutes; Streamlit cannot reach this visual quality and looks generic to a reviewer.
- **Analytics pipeline:** Python 3.11 with pandas, numpy, scikit-learn, xgboost, shap. Runs offline and writes JSON into `web/public/data/`. The site is then fully static and fast.
- **Client-side logic:** the Impact Simulator and CSV upload preview run in TypeScript in the browser (papaparse for CSV).
- **Optional LLM tagger:** if `ANTHROPIC_API_KEY` is set, `pipeline/tag_creatives.py` tags real competitor ads with a small, fast Claude model (look up the current model id in Anthropic's docs; do not guess one). Without a key, use the rule-based tagger (keyword and regex rules for English and Arabic) and the tags already in the CSV.
- Do **not** mix in Tremor packages: Tremor Blocks require Tailwind v3.4 and conflict with current shadcn setups. Use Tremor only as a visual reference.

Fallback only if the Next.js build is blocked for over 45 minutes: Streamlit with a custom theme (`.streamlit/config.toml`), same pages, same JSON outputs. Tell Jumana before switching.

## 2. File layout

```
spotnxt-signal/
  CLAUDE.md
  PRD.md
  README.md
  pipeline/
    requirements.txt
    generate_data.py        # simulated brand + competitor + calendar data
    tag_creatives.py        # rule-based tagger, optional LLM tagger
    analyse.py              # detectors + recommendations -> JSON
    import_competitors.py   # validates and normalises the real CSV
    run_all.sh              # generate (if needed) -> tag -> analyse
  data/
    real/competitor_ads.csv          # Jumana's collected ads (may be absent)
    real/competitor_ads_TEMPLATE.csv # header row + 2 example rows
    simulated/*.csv
  web/
    app/
      layout.tsx
      page.tsx                 # Overview
      actions/page.tsx         # Action Plan (the hero page)
      creative/page.tsx        # Creative Intelligence
      competitors/page.tsx     # Competitor Radar
      simulator/page.tsx       # Impact Simulator
      ledger/page.tsx          # Learning Loop
      architecture/page.tsx    # how it works + data sources
    components/...
    lib/data.ts                # typed loaders for /public/data/*.json
    public/data/*.json         # written by pipeline/analyse.py
```

Put the JSON contract (TypeScript types) in `web/lib/types.ts` and mirror it in `analyse.py` so both sides agree.

## 3. Data

### 3.1 Simulated brand data (`generate_data.py`)

Brand: "Demo Brand (simulated)", a Dubai modest-fashion D2C label. Never use a real brand name for the simulated brand.

- Period: 1 Jun 2026 to 13 Dec 2026, daily.
- Budget: about AED 50,000 per month, across 6 campaigns, 18 ad sets, about 60 ads (ads start and stop over time, so not all run every day).
- Columns exactly as PRD Section 5.2 `ads_daily` and `creatives`.
- Realistic ranges (simulated, keep them plausible, and state them in the README as assumptions): CPM AED 15 to 45, link CTR 0.6% to 2.5%, conversion rate from link click 1% to 4%, AOV AED 250 to 450, gross margin 50%.
- Seasonality: lift during UAE National Day and Eid Al Etihad (late Nov to early Dec), White Friday (late Nov), DSF (from 4 Dec 2026).
- Fatigue: each ad's CTR decays with cumulative frequency; some ads cross frequency 3.5 and lose 30% or more CTR.

**Planted patterns** (so the models find a coherent story; keep effects moderate, add noise):
1. Arabic or bilingual UGC video with an occasion hook: about 1.4x ROAS vs English studio image.
2. 6 to 8 English studio-image ads are fatigued and below breakeven ROAS 2.0 in the last 14 days: this is the wasted spend.
3. Discount above 30%: CTR up about 15%, ROAS flat or down (margin loss). 15 to 20% off plus a gift performs as well.
4. Retargeting and purchaser lookalike ad sets: higher ROAS but under 20% of spend.
5. Reels placement: higher hook rate for video.

### 3.2 Competitor ads

- Simulated set: 150 ads from 8 fictional brands named "Brand A (simulated)" to "Brand H (simulated)". Planted: "Ramadan bundle" offers in Arabic video are rare (a gap); "free shipping" image ads are crowded and long-running.
- Real set: `data/real/competitor_ads.csv`, columns as PRD Section 5.2 `competitor_ads`. `import_competitors.py` must: validate columns, trim whitespace, parse dates (DD/MM/YYYY and YYYY-MM-DD), compute `days_live = snapshot_date - start_date`, fill missing tags via the tagger, drop exact duplicates, and print a short report (rows loaded, rows dropped and why).
- Write `competitor_ads_TEMPLATE.csv` with the header and 2 clearly fake example rows, so Jumana can fill it from the Meta Ad Library website by hand.
- In the UI, real brand names from the CSV are shown as collected; never invent spend or performance for real competitors. The only real-competitor signals are: days live, format, language, offer, hook, occasion, count of ads.

### 3.3 Calendar (real dates, with source links stored in the data)

- DSF: 4 Dec 2026 to 17 Jan 2027
- Ramadan and Eid season (Dubai retail calendar): 8 Feb to 14 Mar 2027; Ramadan expected to start 8 Feb 2027; Eid Al Fitr expected 9 or 10 Mar 2027
- Eid Al Adha (Eid in Dubai): 13 to 23 May 2027
- Dubai Summer Surprises: 1 Jul to 29 Aug 2027
Sources are listed in PRD Section 13. Show "expected, depends on moon sighting" next to Ramadan and Eid.

## 4. Analysis (`analyse.py`) and the JSON it writes

- `kpis.json`: last 30 days spend, revenue, ROAS, CPA, new customers, wasted spend (definition in PRD 5.3), each with delta vs prior 30 days; daily series for the top chart.
- `drivers.json`: XGBoost regressor on ad-level 7-day ROAS with features: format, language, hook_type, offer_type, discount bucket, occasion, audience_type, placement, model_shown. Time-based split (train before the last 4 weeks, test on them). Output: holdout R² and MAE, mean absolute SHAP per feature value (top 12), and for each top driver a plain-English sentence (generated by template, not by LLM), e.g. "Arabic UGC video lifts predicted ROAS by 0.6 on average."
- `fatigue.json`: per ad, first-7-day CTR, last-7-day CTR, change %, frequency, ROAS last 14 days, flag.
- `competitors.json`: source (real|simulated), ad count by brand, days-live distribution, top long-running ads (30+ days), share of ads by language, offer, format, occasion.
- `gaps.json`: matrix of offer_type × language × format with (a) competitor ad count, (b) median competitor days live, (c) brand ROAS where the brand has data. Label cells: gap (low competitor count, brand ROAS above median), proven-crowded, untested.
- `actions.json`: action list per PRD Section 7, with `id, type, title, reason, evidence_ref, impact_low_aed, impact_high_aed, confidence (high|medium|low), urgency, priority, affected_ids`. Impact range = point estimate ±(holdout MAE-based or bootstrap spread). Sort by priority. Expect 8 to 12 actions.
- `ledger.json`: 10 past actions (simulated, dated Sep to Nov 2026) with forecast vs measured impact and status, plus hit rate per action type.
- `meta.json`: data source flags, generated_at timestamp, seed, assumptions list (margin, thresholds).

Write a short test (`pipeline/test_outputs.py`) that loads every JSON and checks keys, no NaN, and that action impacts are non-negative and sorted.

## 5. Pages

Global: left sidebar (icon-collapsible, shadcn `sidebar-07` pattern), header with breadcrumb, date-range label, data-source badge ("Simulated data" or "Competitor ads: real, collected 14 Dec 2026"), light theme default with a dark toggle.

1. **Overview** (`/`): headline sentence that answers "so what" (e.g. "AED 6.2k of last month's spend went to ads below breakeven. 9 actions could add about AED 18k to 24k a month."). Four KPI cards only: Spend, ROAS, CPA, Wasted spend, each with delta and sparkline. One top chart (spend vs revenue, daily, with calendar events as vertical markers). Below: "Top 3 actions" preview linking to Action Plan.
2. **Action Plan** (`/actions`), the hero page: ranked list of action cards. Each: type tag, title, one-line reason, AED range, confidence pill, "View evidence" (opens a side sheet with the chart or table), Accept / Dismiss buttons (local state only, persisted in localStorage). Filter by type and confidence. Total "AED at stake" at the top.
3. **Creative Intelligence** (`/creative`): conclusion line, SHAP bar chart (horizontal, diverging, neutral for negative, accent for positive), holdout R² and MAE shown plainly, fatigue table with sortable columns and a small CTR-decay sparkline per ad.
4. **Competitor Radar** (`/competitors`): source badge, longest-running ads table (brand, format, language, offer, days live, headline), share charts (language, offer, format), gap matrix as a compact heatmap with a legend. CSV upload button: parse in browser, validate columns, show a preview and the same charts for the uploaded file (in-session only).
5. **Impact Simulator** (`/simulator`): checklist of actions with toggles and, for budget shifts, a slider capped at 20%. Live totals: projected monthly revenue, ROAS, CPA, new customers, wasted spend, before vs after. Show the formula in a collapsible "How this is calculated" panel.
6. **Learning Loop** (`/ledger`): table of past actions, forecast vs measured, hit rate per action type, one chart of forecast error over time. Explain in two sentences how confidence updates.
7. **Architecture** (`/architecture`): the 5-step loop as a clean diagram (build with simple HTML and CSS boxes and arrows, or an SVG; no stock illustrations), data sources table with real/simulated status and limits, and the production path (Marketing API, weekly Ad Library snapshots, TikTok Creative Center, Google Ads Transparency Center).

Copy rules: plain English, sentences not slogans, numbers with units (AED 6,200, 2.4x ROAS, 1.3%). No "unlock", "supercharge", "AI-powered", "revolutionise". No emoji.

## 6. Design system

Study these before writing UI code (all checked to load on 13 Dec 2026):

| Reference | URL | Use it for |
|---|---|---|
| Linear UI redesign | https://linear.app/now/how-we-redesigned-the-linear-ui | Neutral UI, sparing accent, Inter Display headings, sidebar hierarchy |
| Vercel Geist colours | https://vercel.com/geist/colors | Colour step logic: 100-300 backgrounds, 400-600 borders, 700-800 solid, 900-1000 text |
| Vercel Geist overview | https://vercel.com/geist | Geist Sans and Geist Mono type |
| Radix Colors scale | https://www.radix-ui.com/colors/docs/palette-composition/understanding-the-scale | 12-step semantic scale for success, warning, danger |
| shadcn/ui Blocks | https://ui.shadcn.com/blocks | Start from `npx shadcn add dashboard-01` and `sidebar-07` |
| shadcn/ui Charts | https://ui.shadcn.com/charts | Area, bar, line charts and tooltips |
| Tremor Blocks | https://blocks.tremor.so/getting-started | Visual reference for KPI cards, bar lists, spark charts, filter bars, empty states (do not install) |
| Mobbin dashboard essay | https://mobbin.com/blog/what-good-dashboard-design-looks-like | Answer the "so what"; restraint; annotate charts |
| Plausible dashboard | https://plausible.io/docs/guided-tour | One top graph with metric tabs, breakdown panels, click-to-filter |
| Refero best practices | https://refero.design/p/dashboard-ui-best-practices/ | 3 to 4 KPIs, line for trends, bar for comparison, no pies, WCAG contrast |
| Mobbin screens | https://mobbin.com/explore/web/screens/modern-dashboard-design | Real screens (Amplitude, Mixpanel, Stripe, Supabase, Hex) |
| Untitled UI dashboards | https://untitledui.com/react/components/dashboards | Preview layouts only (code is paid) |

**Tokens (implement as CSS variables in `globals.css`, mapped to shadcn theme vars):**
- Font: Geist Sans for UI, Geist Mono for numbers in tables and KPI values (`font-variant-numeric: tabular-nums`). Sizes: 12, 13, 14 (body), 16, 20, 24, 30. Headings weight 600, body 400. Letter-spacing -0.01em on headings 20px and up.
- Neutral: zinc or slate scale. Background white (dark: near-black zinc 950), surface zinc 50, borders zinc 200 (dark: zinc 800), secondary text zinc 500, primary text zinc 950.
- One accent: deep teal (for example Tailwind `teal-700`, dark mode `teal-400`), used only for primary buttons, selected nav, focus rings and the "positive driver" chart colour.
- Semantic: green for gains, red for losses, amber for warnings, each from its 12-step scale (light background step for pills, solid step for text).
- Charts: neutral grey for baseline series, accent for the series that matters, at most 3 colours per chart, thin gridlines, no 3D, no pies or donuts.
- Spacing on a 4px grid (use 4, 8, 12, 16, 24, 32). Card radius 8px, 1px border, no shadow or `shadow-xs` at most. Max content width 1280px.
- Density: table row height 40px, 13px text in tables.

**Do not:** gradients (purple, blue or any), glassmorphism, glow, neon, emoji, sparkle or robot icons, "AI" badges, hero illustrations, animated counters, lorem ipsum, centred marketing layouts inside the app, more than one accent colour.

**States:** every list and chart has an empty state and a loading skeleton. Focus rings visible. Contrast meets WCAG AA (check with the browser's contrast tool).

## 7. README.md must contain

1. One-paragraph summary and the live link.
2. Screenshot of the Action Plan page.
3. Architecture (the 5-step loop) and data sources table with real vs simulated.
4. Assumptions (margin 50%, breakeven ROAS 2.0, fatigue thresholds, diminishing returns 0.7) stated as assumptions.
5. How to run: `cd pipeline && pip install -r requirements.txt && bash run_all.sh`, then `cd web && npm install && npm run dev`.
6. How to load real competitor ads: fill `data/real/competitor_ads.csv` from the template, rerun `run_all.sh`.
7. Limits (copy PRD Section 11).

## 8. Acceptance checks (run all before saying done)

- `python pipeline/test_outputs.py` passes.
- `npm run build` passes with no type errors and no console errors in the browser.
- Every page renders at 1440px and 390px width without horizontal scroll (tables may scroll inside their container).
- "Simulated data" badge visible on every page that uses simulated brand data.
- Removing `data/real/competitor_ads.csv` and rerunning still works (falls back to simulated); adding it switches the badge.
- Uploading the template CSV on Competitor Radar shows a preview and charts; a CSV with a missing column shows a clear error.
- Action Plan shows 8 to 12 actions, sorted by priority, each with AED range, confidence and reason; Accept/Dismiss persists on reload.
- Impact Simulator totals change when toggles change and match the sum of selected actions.
- `grep -rnP "\x{2014}" --exclude-dir=node_modules .` (em dash, U+2014) returns nothing outside `node_modules`.
- Take screenshots of every page (Playwright or the browser) and check alignment, spacing and text overflow before handing over.

## 9. Deploy

1. Create a GitHub repo `spotnxt-signal` (public, so the reviewer can see code) and push. Ask Jumana before creating or pushing.
2. Import the repo in Vercel, set the root directory to `web`, framework Next.js, deploy. JSON in `public/data` is committed, so no Python runs on Vercel.
3. Check the live URL on desktop and phone.

## 10. Order of work and cut order

Order: pipeline data + analysis (JSON) → layout shell and tokens → Action Plan → Overview → Creative → Competitors → Simulator → Architecture → Ledger → README → deploy.

Cut order if short on time (cut from the top): Ledger page (keep a section on Architecture instead), dark mode, CSV upload in browser (keep the pipeline import), LLM tagger (keep rule-based), mobile polish beyond no-overflow.
