# Spotnxt Signal

**Live demo: https://jumanak825-lang.github.io/spotnxt-signal/**

Spotnxt Signal is a data intelligence layer for a UAE D2C brand's paid social. It reads three things at once: the brand's own ad results, what competitors are running in the Meta Ad Library, and the UAE retail calendar. It turns them into one ranked action queue, where every action carries an expected AED impact, a confidence level, a one line reason, and the evidence behind it. The point is not another dashboard. A dashboard tells you ROAS fell; this tells you which four ads to pause, which AED 832 to move, what that is worth next month, and then measures whether it was right. The brand performance data in this prototype is **simulated**, labelled as such on every page and every chart that uses it. Every AED figure in the interface is computed from that data by code in `pipeline/analyse.py`. None of them are written by hand.

## Screenshot: the Action Plan

![The Action Plan page, with nine ranked actions, eight carrying an AED range, each with a confidence pill and a reason](screenshots/desktop/actions.png)

Screenshots of all seven pages, desktop at 1440px and phone at 390px, are in [`screenshots/`](screenshots/).

## Architecture: the 5 step loop

| Step | What happens | Output |
|---|---|---|
| 1. Collect | Own performance daily from the Marketing API, competitor ads snapshotted weekly from the Ad Library, and the UAE retail calendar. | `ads_daily`, `competitor_ads`, `calendar` |
| 2. Structure | Every creative, the brand's own and the competitors', is tagged against one fixed taxonomy: format, language, hook, offer, occasion. A human can correct a tag and the correction is kept. | `creatives` |
| 3. Detect | Four detectors run on the structured data: creative drivers, ad fatigue, long running competitor ads, and market gaps. | `drivers`, `fatigue`, `competitors`, `gaps` |
| 4. Recommend | Each detector output becomes an action with one score: expected AED impact, weighted by confidence and urgency. | `actions` |
| 5. Learn | Accepted actions go to the ledger. After 14 days the measured change is compared with the forecast, and each action type's confidence follows its own hit rate. | `ledger`, updated confidence |

Step 5 feeds step 3, which is the only part of this that improves with time.

The pipeline is Python and runs offline. It writes eight JSON files into `web/public/data/`, and the Next.js site reads them at build time, so the deployed site is fully static and no Python runs on the server. The TypeScript contract in `web/lib/types.ts` mirrors what `analyse.py` writes.

### Data sources, real against simulated

| Layer | Source | In this prototype | What it gives | What it will not give |
|---|---|---|---|---|
| Own performance | Meta Marketing API, Insights endpoint | **Simulated** | Spend, impressions, reach, frequency, clicks, actions, revenue | Asset breakdowns cover only impressions, clicks, spend, reach, actions and action values. Default attribution is 7 day click. |
| Competitor ads, Meta | Meta Ad Library website | **Simulated, real CSV supported** | Creative, copy, page, platforms, start date | No spend, reach or impressions for commercial ads. Outside the EU inactive commercial ads are not kept, so duration needs repeated snapshots. |
| Competitor ads, TikTok | TikTok Creative Center, Top Ads | Roadmap | High performing ads by region, industry and objective | No spend. |
| Competitor ads, Google | Google Ads Transparency Center | Roadmap | Advertiser, verified location, ads by date and location | No spend. |
| Calendar | UAE government public holiday schedule, Khaleej Times and Gulf News date reports | **Real** | Festival, sale and religious dates with source links | Moon sighting can shift Ramadan and Eid by a day. White Friday is estimated and has no official date, so it carries no source. |
| Commerce | Shopify or WooCommerce | **Simulated** | Orders, AOV, new against returning customers | Needs brand consent to connect. |

The own performance columns are named to match the Marketing API, so a real export replaces the simulated one without a schema change. The competitor layer already loads a real CSV when one is present: see "Loading real competitor ads" below.

### Models

The creative driver model is an XGBoost regressor on ad level 7 day ROAS, one row per ad per week, spend weighted, with a time based split: it trains on everything up to 15 Nov 2026 and is tested on the four weeks after that, which it never saw. Holdout **R squared 0.37, MAE 1.57 ROAS**, against 2.04 for predicting the account average every time. That is a modest model and the app says so on the Creative Intelligence page rather than burying it. SHAP splits each prediction into the contribution of each attribute, which is what the driver chart shows.

## How calendar dates are known

The calendar is real data, and each row records how its date is known, because the basis differs and the app should not present an estimate as a confirmed date.

| Basis | Meaning | Rows |
|---|---|---|
| `fixed` | Set in the UAE public holiday schedule, same dates each year | Eid Al Etihad, UAE National Day: 2 and 3 December |
| `announced` | Published by the organiser for that edition | Dubai Shopping Festival, Dubai Summer Surprises |
| `moon_sighting` | Expected, confirmed only on sighting | Ramadan, Eid Al Fitr, Eid Al Adha |
| `estimated` | No official date exists, derived from a known anchor | White Friday, estimated from Black Friday, 27 Nov 2026 |

A row with basis `estimated` carries no source URL, because no published source supports it. The chart legend and the Overview caption both say so.

## Assumptions

These are starting points set in one place in the pipeline, not industry facts, and they are listed in the app on the Architecture page as well.

| Assumption | Value | Why |
|---|---|---|
| Impact unit | Contribution margin | Every action impact is AED of contribution margin a month, which is why the actions can be added together. Revenue and margin saved are different units and are never summed. An action that grows revenue is converted at the margin that revenue earns after its discount. |
| Gross margin | 50% | Assumed for the simulated brand, at full price. Sets breakeven ROAS. |
| Breakeven ROAS at full price | 2.0x | 1 / gross margin. Only correct with no discount. |
| Breakeven ROAS when discounted | Per ad | Cost of goods is a fixed share of the full price, so a discount comes straight out of margin. Each ad is judged against its own bar: 2.43x at 15% off, 3.50x at 30% off, 6.00x at 40% off. Judging a discounted ad against a flat 2.0x calls it profitable when it is not. |
| Fatigue CTR drop | 30% | Starting threshold, configurable. |
| Fatigue frequency | 3.5 | Lifetime frequency above this counts toward the flag. |
| Learning phase | 7 days | Ads younger than this are excluded from waste and pause actions. |
| Diminishing returns factor | 0.7 | Applied to moved budget, because the receiving ad set will not hold its ROAS at a higher spend. |
| Budget move cap | 20% | Of the source ad set, per step. |
| Novelty discount | 0.5 | Applied to market gap cells, which are thinly tested by definition. |
| Test budget | 10% of monthly spend | The budget assumed behind a new creative or gap test. |
| Seasonal lead time | 90 days | How far ahead a calendar event raises an action. The action is raised on the measured readiness gap; it carries an AED figure only where the occasion advantage is stable. |
| Driver materiality floor | 10% of holdout MAE | A driver effect smaller than this is not separable from the model's own error, so it raises no action. |
| Minimum ad week spend | AED 120 | Below this an ad week is left out of the driver model, because its ROAS is too noisy to learn from. |

The PRD sets the brand's starting budget at about AED 50,000 a month. The simulated account ramps across the period rather than holding flat, from about AED 11k in a partial June to AED 78k in November, averaging about AED 57k over the full months. That is why the Overview shows AED 70,350 for the last 30 days: it is a growing account at its seasonal peak, not a flat AED 50k one.

The simulated account sits inside these ranges, which are plausible for UAE modest fashion but are not measurements of any real brand: CPM AED 15 to 45, link CTR 0.6% to 2.5%, conversion rate from link click 1% to 4%, AOV AED 250 to 450. The generated account comes out at about 3.3x ROAS, CPM AED 29, link CTR 1.24%, CVR 2.46%, AOV about AED 310.

Everything is seeded (seed 42), so the same numbers appear on every run.

## How to run

Python 3.11 or newer, and Node 20 or newer.

```bash
# 1. The pipeline: generate simulated data, tag creatives, analyse, test
cd pipeline
pip install -r requirements.txt
bash run_all.sh

# 2. The site
cd ../web
npm install
npm run dev        # http://localhost:3000
```

`bash run_all.sh --fresh` regenerates the simulated dataset from scratch rather than reusing what is in `data/simulated/`.

Other useful commands:

```bash
python pipeline/test_outputs.py   # 465 checks over the eight JSON files
cd web && npm run build           # production build, no type errors expected
node screenshots/shoot.mjs        # every page at 1440px and 390px, fails on console errors or horizontal overflow
```

## Loading real competitor ads

The app works with no real data at all: it falls back to 150 simulated competitor ads from eight fictional brands, and the badge in the header says so. To use real ads collected by hand from the Meta Ad Library:

1. Open `data/real/competitor_ads_TEMPLATE.csv`. It has the header row and two clearly fake example rows.
2. Save your own rows as `data/real/competitor_ads.csv`, using the same header. Dates can be `DD/MM/YYYY` or `YYYY-MM-DD`. Tag columns that you leave blank are filled by the tagger.
3. Run `bash pipeline/run_all.sh` again.

The importer validates the columns, trims whitespace, parses both date formats, computes `days_live` from the snapshot date, drops exact duplicates, and prints what it read, kept and dropped and why. A missing column stops it with a message naming the column. The header badge switches to "Competitor ads: real, collected [date]" and the Competitor Radar page says the same.

There is also an upload button on the Competitor Radar page that parses a CSV in the browser and redraws the share charts and the longest running table for it. That is a preview, in session only: it is not sent anywhere, it is not stored, and it does not change the action list. The pipeline import is the real path.

If `ANTHROPIC_API_KEY` is set, `pipeline/tag_creatives.py` uses a small Claude model to tag ads whose tags are missing. Without a key, it uses the rule based tagger, which handles English and Arabic with keyword and regex rules. The rule based path is the default and the app does not depend on the key.

## Limits

- **No competitor spend data** exists for commercial ads, so "winner" uses longevity as a proxy. This is stated in the UI, next to the table that uses it.
- **Attribution:** Meta's default is 7 day click, so these numbers differ from Shopify. Ledger measurement uses the same window throughout.
- **Small accounts** have thin data. Confidence drops rather than the threshold moving.
- **Tagger errors**, Arabic copy especially, skew the drivers. A human can correct a tag and the correction is logged.
- **Scraping** the Ad Library at scale may conflict with Meta's terms, so the prototype uses a manual, small sample.
- **Synthetic data** can make any model look good. The demo labels it, plants only plausible and moderate patterns, and reports holdout error as measured rather than tuned.

Two more limits that are specific to this prototype:

- The ledger is simulated history for September to November 2026. It shows how the loop reports on itself, not a track record.
- The Impact Simulator does not model interaction between actions. Two actions that both move budget into the same ad set would in reality compete for the same headroom.

## Deploying

The live demo is on GitHub Pages, built and published by
[`.github/workflows/pages.yml`](.github/workflows/pages.yml) on every push to
`main`, so the site always matches the committed code. Every route is
prerendered, so it needs no server.

To reproduce that build locally:

```bash
cd web
GITHUB_PAGES=true npm run build   # static export into web/out, base path /spotnxt-signal
```

`GITHUB_PAGES=true` is the only thing that turns on the static export, the
`/spotnxt-signal` base path, and a build without link prefetching. Without it
the build is an ordinary Next.js build, which is what Vercel runs: import the
repo in Vercel, set the **root directory to `web`**, framework Next.js, and
deploy. The JSON in `web/public/data` is committed, so no Python runs on either
host.

The `gh-pages` branch holds an earlier hand built export and is no longer used:
the workflow publishes straight from the build artifact.

## Repository layout

```
spotnxt-signal/
  pipeline/
    generate_data.py       simulated brand, competitor and calendar data, seeded
    tag_creatives.py       rule based tagger for English and Arabic, optional Claude tagger
    import_competitors.py  validates and normalises the real competitor CSV
    analyse.py             detectors, recommendation engine, writes the eight JSON files
    test_outputs.py        465 checks over those files
    verify_patterns.py     checks the planted patterns actually landed in the generated data
    run_all.sh             generate, tag, analyse, test
  data/
    simulated/             the generated CSVs
    real/                  competitor_ads.csv goes here, template alongside it
  web/                     Next.js App Router, TypeScript, Tailwind, shadcn/ui, Recharts
    lib/types.ts           the JSON contract, mirrored in analyse.py
    public/data/           written by analyse.py, committed
  screenshots/
    shoot.mjs              Playwright: every page at two widths, fails on console errors or overflow
```
