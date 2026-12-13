# PRD: Spotnxt Signal (Data Intelligence layer)

Author: Jumana Faby Khan, for the Spotnxt Product Manager (Data) Intern task
Status: v1, prototype scope for submission on 14 Dec 2026
Companion file: `CLAUDE.md` (build instructions for Claude Code)

> Data honesty rule for this whole document: every market fact has a source link in Section 13. Every performance number about the example brand is **simulated** and is labelled that way in the app. No number in this PRD about the brand is a real result.

---

## 1. The brief, in one line

Balajii's ask (12 Dec 2026): turn advertising and competitor data into intelligence, intelligence into decisions, and decisions into revenue. Not a dashboard.

**Spotnxt Signal** is the answer: a loop that reads a brand's own ad results, live competitor ads and the UAE retail calendar, and produces a **ranked action queue**. Each action carries an expected AED impact, a confidence level, a one-line reason and the evidence behind it. Every accepted action is logged and measured, so the system learns which recommendations actually pay.

## 2. Context: where this fits in Spotnxt today

From spotnxt.com (read 12 to 13 Dec 2026), Spotnxt already has six pillars: Launch, Create, Competitors, Optimise, Retarget & Close, and an AI Agent. Relevant details:

- Competitor ads are "ranked by how long they keep running"; briefs are original and never copy wording, prices or trademarks.
- Optimise shows fixes "with a ₹ impact estimate and a track record" and can apply them with undo.
- Budgets move "at most 20% at a time"; nothing changes without approval unless Autopilot is on.
- Pricing: Starter ₹4,999, Growth ₹14,999, Scale ₹24,999 per month, Enterprise custom.
- Integrations: Meta Ads, Google Ads, Instagram, WhatsApp Business, Messenger, Shopify, WooCommerce, Meta Pixel / Conversions API.
- The dashboards on the site are marked "Illustrative example · sample data".

**So the PM opportunity is not another feature.** Spotnxt has the parts. Signal is the **intelligence layer that joins them**: one data model across own performance, competitor activity and seasonality, one scoring method for every recommendation, and one ledger that proves which recommendations made money. That ledger is also the sales story for Spotnxt's first market outside India (founder publicly weighing UAE vs US for the first subsidiary).

## 3. Problem and users

**Problem.** A UAE D2C brand sees numbers in Ads Manager and competitor ads in the Ad Library, but nobody connects them into "do this next, it is worth AED X". Result: spend keeps flowing to tired creatives, offers copy competitors, Arabic vs English creative is decided by gut, and seasonal peaks (DSF, Ramadan, Eid) are planned late.

**Primary user: founder or marketing lead of a UAE D2C brand** (AED 20k to 200k a month on Meta). Job: "Tell me the 5 things to change this week and what each is worth."

**Secondary user: agency media buyer** running 5 to 30 accounts. Job: "Show me which client accounts need action today, ranked by money at stake."

**Not the user (for now):** enterprise brands with in-house data teams and MMM.

## 4. Landscape: what exists and where Signal is different

| Product | What it does (from its own site) | Take from it | Signal's difference |
|---|---|---|---|
| Foreplay | Swipe File, Discovery ad search, Spyder competitor tracking, Lens creative analytics, Briefs, API, MCP | Competitor tracking as a continuous feed; enriched ad data via API | Ties competitor moves to the brand's own results and an AED action |
| Motion | Creative analytics for Meta, TikTok, YouTube, LinkedIn; AI tags for asset type, visual format, hook, angle; competitor agent | Tag taxonomy (hook, format, angle); metric definitions (thumbstop, hold rate) | Tags feed a model that predicts ROAS lift, not only a report |
| Madgicx AI Marketer | 24/7 ad account audits, recommendations, approve-then-launch or autonomous | Approval workflow | Every action carries a measured outcome, not only an estimate |
| Triple Whale Moby Agents | Agents for creative fatigue, revenue pacing, revenue anomalies; Slack and email delivery | Fatigue as a named alert; push delivery | UAE seasonality and Arabic/English language as first-class features |
| Spotnxt (today) | Audits, competitor ranking by longevity, ₹ impact estimates, 20% budget cap | Longevity signal, guardrails, track record | Signal unifies these into one queue with a learning loop |

Positioning line for the pitch: **"Others show what happened. Signal tells you what to do next, what it is worth, and later proves whether it worked."**

## 5. Data: what to collect

### 5.1 Sources, and what is real vs simulated in the prototype

| Layer | Source | What it gives | Limits (verified) | In prototype |
|---|---|---|---|---|
| Own performance | Meta Marketing API, Insights endpoint (ad, ad set, campaign, account) | impressions, reach, clicks, spend, actions, cost_per_action_type, cpm; breakdowns such as age, gender, country, region, publisher_platform, platform_position, device_platform, frequency_value; Dynamic Creative asset breakdowns (body_asset, image_asset, title_asset, video_asset) | Asset breakdowns support only impressions, clicks, spend, reach, actions, action_values. Default attribution is 7d_click | **Simulated**, same column names as the API so a real export plugs in |
| Competitor ads (Meta) | Meta Ad Library website | All **active** ads across Meta technologies: creative, copy, page, platforms, start date | No spend, reach or impressions for commercial ads. Outside the EU, inactive commercial ads are not kept, so duration must be captured by repeated snapshots. The Ad Library API returns non-EU commercial ads only if they also reached the EU | **Real**: Jumana collects 60 to 100 ads from about 8 UAE modest-fashion brands into a CSV. Simulated fallback set ships with the app |
| Competitor ads (TikTok) | TikTok Creative Center, Top Ads | High-performing ads filterable by region, industry and campaign objective; Spotlight shows likes, CTR benchmark percentile and budget level | UAE (AE) is one of the 28 regions in Creative Center's Top Ads filter, per the region lists of two independent Top Ads scrapers (Apify tidytools and xtech); TikTok's own filter list loads dynamically and could not be read directly | Roadmap |
| Competitor ads (Google) | Google Ads Transparency Center | Advertiser name, verified location, ads filterable by date and location, topic label | No spend; recipient counts only in some regions | Roadmap |
| Calendar | Dubai 2027 retail calendar; UAE Astronomy Centre Ramadan estimate | DSF 4 Dec 2026 to 17 Jan 2027; Ramadan and Eid season 8 Feb to 14 Mar 2027; Eid Al Fitr expected 9 or 10 Mar 2027; Dubai Summer Surprises 1 Jul to 29 Aug 2027 | Moon-sighting dates can shift by a day | **Real** dates |
| Commerce | Shopify / WooCommerce (Spotnxt already integrates) | Orders, AOV, new vs returning customer, margin | Needs brand consent | **Simulated** |
| Public benchmark dataset | Kaggle "Sales Conversion Optimization" (anonymous organisation's Facebook campaign: ad_id, age, gender, interest, Impressions, Clicks, Spent, Total_Conversion, Approved_Conversion; 1,143 rows) | A real-world sanity check for CTR and conversion distributions | Not UAE, not fashion, no revenue | Optional cross-check only |

**Pitch framing:** the competitor layer is live UAE data; the performance layer is simulated in the demo and plugs into a client's own Meta account through the Marketing API in production.

### 5.2 Data model (the schema Claude Code builds)

`ads_daily` (one row per ad per day, Meta Insights shape)
`date, campaign_id, adset_id, ad_id, objective, audience_type (broad|interest|lookalike|retargeting), age_band, placement (feed|stories|reels), spend_aed, impressions, reach, frequency, clicks, link_clicks, video_3s_views, thruplays, add_to_cart, purchases, revenue_aed, new_customers`

`creatives` (one row per ad, structured by the tagger)
`ad_id, format (image|video|carousel|ugc_video), language (ar|en|bilingual), hook_type (problem|offer|social_proof|product_demo|occasion|founder), offer_type (none|percent_off|bundle|free_shipping|gift|bnpl), discount_pct, occasion (none|dsf|ramadan|eid|white_friday|national_day), model_shown (yes|no), cta, headline, primary_text, first_seen`

`competitor_ads` (one row per ad snapshot, real CSV or simulated)
`snapshot_date, brand, page_name, ad_library_id, start_date, platforms, format, language, hook_type, offer_type, discount_pct, occasion, headline, primary_text, landing_domain, is_active`

`calendar`
`event, start_date, end_date, type (festival|religious|sale), source_url`

`actions_ledger` (the learning loop)
`action_id, created_at, type, target_ids, expected_impact_aed, confidence, status (proposed|accepted|rejected|measured), measured_impact_aed, measured_at`

### 5.3 Derived metrics (definitions match Motion's public metric guide)

- CTR (link) = link_clicks / impressions
- Hook rate (thumbstop) = video_3s_views / impressions
- Hold rate = thruplays / video_3s_views
- CPA = spend / purchases; ROAS = revenue / spend; AOV = revenue / purchases
- Breakeven ROAS = 1 / gross margin (simulated brand margin 50%, so breakeven ROAS 2.0)
- Wasted spend = spend on ads whose 7-day ROAS is below breakeven and not in a learning phase (fewer than 7 days live)

## 6. How it works: the 5-step loop

1. **Collect.** Pull own performance daily; snapshot competitor ads weekly (repeat snapshots turn "start date" into "days live" and catch ads that stop); load the calendar.
2. **Structure.** An LLM tagger turns each creative (own and competitor) into the `creatives` row above, so ads become comparable. Fixed taxonomy, so tags are consistent; a human can correct a tag and the correction is saved.
3. **Detect.** Four detectors:
   - **Creative drivers:** XGBoost on creative tags + audience + placement against 7-day ROAS; SHAP shows which features lift or drag ROAS. Validate on a time-based holdout (last 4 weeks), report R² and MAE.
   - **Fatigue:** for each ad, rolling 7-day CTR vs its own first-7-day CTR, plus frequency. Flag when CTR has fallen by 30% or more and frequency is above 3.5 (thresholds are configurable and labelled as starting assumptions, not industry facts).
   - **Competitor winners:** competitor ads live 30+ days are treated as "likely profitable" (an advertiser rarely keeps paying for a losing ad). This is a proxy, and the app says so.
   - **Market gaps:** a matrix of offer type × language × format × occasion. Cells where the brand's own data shows strong ROAS but few competitors run ads are **gaps**; cells crowded by competitors with long-running ads are **proven angles** worth testing.
4. **Recommend.** Every detector output becomes an action with a common score (Section 7).
5. **Learn.** Accepted actions go into the ledger. After 14 days, measure the real change against the forecast using the ads not touched as a baseline. The confidence of each action type is updated from its hit rate (shown as "worked 7 of 9 times for this account").

## 7. Recommendation engine

**Action types (prototype):**

| Type | Trigger | Expected impact formula (simulated inputs) |
|---|---|---|
| Pause fatigued ad | Fatigue flag and ROAS below breakeven | Saved AED = next-30-day spend at current rate × (1 − ad ROAS / breakeven ROAS) |
| Shift budget | ROAS gap between ad sets above 1.0 | Extra revenue = moved AED × (ROAS target − ROAS source) × 0.7 diminishing-returns factor; move capped at 20% per step |
| New creative from driver | SHAP shows a feature with strong positive effect underused (under 20% of spend) | Extra revenue = test budget × predicted ROAS lift from the model |
| Close a market gap | Gap cell found | Extra revenue = test budget × brand's ROAS in that cell × 0.5 novelty discount |
| Seasonal prep | Calendar event within 21 days and no matching creative | Extra revenue = last comparable season's revenue lift × share of spend ready |
| Offer correction | Discount above 30% with ROAS no better than 20% offers | Margin saved = revenue × (discount gap) |

**Score:** `priority = expected_impact_aed × confidence × urgency`, where urgency rises as a calendar event gets close or as waste accrues daily.

**Confidence (High / Medium / Low):** from data volume (spend and conversions behind the estimate), model error on the holdout, and the action type's past hit rate in the ledger.

**Each action card shows:** title, AED impact (range, not a point), confidence, one-line reason, evidence (chart or the ads involved), and Accept / Dismiss. Wording rule: say what to do and why in plain words, for example "Pause 3 English studio-image ads. Their CTR fell 41% in 2 weeks and they return below breakeven. Saves about AED 5.8k to 7.1k a month."

**Guardrails:** no automatic changes in the prototype; budget moves capped at 20% (same rule Spotnxt publishes); never recommend copying a competitor's wording, prices or trademarks (same rule Spotnxt publishes); flag any action whose evidence is under a minimum data threshold as Low confidence.

## 8. Use case with measurable impact (all brand data simulated)

**Brand:** a Dubai modest-fashion D2C label (abayas, modest dresses), AED 50k a month on Meta, about 6 months of history, bilingual audience.

**Why this case is credible (real market facts):**
- UAE e-commerce reached AED 42.2 billion in 2025; apparel and footwear was the largest category at AED 11.4 billion (EZDubai Logistics Hub with Euromonitor).
- Meta reach in the UAE, late 2025: Facebook 9.70 million users (85.0% of population), Instagram 8.05 million (70.5%); TikTok 12.5 million users aged 18+ (DataReportal Digital 2026).
- Global Muslim spending on modest fashion was about USD 347 billion in 2024, projected USD 444 billion by 2029 (State of the Global Islamic Economy 2025/26).
- In Meta's Ramadan 2021 research, 62% of UAE shoppers said content in their local language matters when buying from overseas, and 27% found content creators most influential during Ramadan and Eid (older study; used only to justify language and creator as features, not as a forecast).
- Timing: DSF runs to 17 Jan 2027; Ramadan expected from 8 Feb 2027; Eid Al Fitr 9 or 10 Mar 2027. Today (14 Dec) the brand has about 8 weeks to prepare Ramadan creative.

**Story the demo tells (patterns planted in the simulated data so the models find them):**
1. Arabic and bilingual UGC video with an "occasion" hook beats English studio images on ROAS.
2. Several English studio-image ads are fatigued and below breakeven: that is the wasted spend.
3. Discounts above 30% lift CTR but not ROAS; 15 to 20% plus a gift performs as well with better margin.
4. Retargeting and purchaser lookalikes are under-funded relative to their ROAS.
5. In competitor ads, "Ramadan bundle" offers in Arabic video are rare: a gap; long-running "free shipping" image ads are crowded: proven but saturated.

**Measured impact shown in the app (computed live from the simulated data, never typed in):** monthly wasted spend found and recovered (AED), projected ROAS before vs after, projected extra revenue (AED/month), projected extra new customers, CPA change. The Impact Simulator lets the reviewer toggle each action and see totals move.

## 9. Success metrics

- **North star:** verified AED impact per account per month (measured in the ledger, not forecast).
- **Decision quality:** forecast error on measured actions (target: median within ±25% in pilot; a goal, not a claim).
- **Adoption:** share of proposed actions accepted; time from login to first accepted action.
- **Waste:** share of spend below breakeven ROAS, trend over time.
- **Retention signal:** weekly active accounts that open the action queue.
- **Guardrail:** share of accepted actions that hurt results (should fall as confidence learns).

## 10. Scope

**In the prototype (today):** simulated own data; real-or-simulated competitor CSV import; tagger output stored in CSV (rule-based or LLM, pre-computed); the four detectors; action queue with AED, confidence and reason; Impact Simulator; ledger with simulated measured outcomes for past actions; architecture page; README.

**Next (pilot, 4 to 6 weeks):** live Meta Marketing API connection; weekly Ad Library snapshots; TikTok and Google sources; Arabic-aware tagger evaluation on 200 hand-labelled ads; Slack or WhatsApp digest of the top 3 actions (Spotnxt already has WhatsApp).

**Later:** auto-apply within limits (Spotnxt Autopilot); uplift experiments with holdout ad sets; cross-account benchmarks for agencies.

## 11. Risks and honest limits

- **No competitor spend data** exists for commercial ads, so "winner" uses longevity as a proxy. Stated in the UI.
- **Attribution:** Meta's default is 7-day click; numbers differ from Shopify. Ledger measurement uses the same window throughout.
- **Small accounts** have thin data; confidence must drop, not the threshold.
- **Tagger errors** (especially Arabic copy) skew drivers; humans can correct tags and corrections are logged.
- **Scraping** the Ad Library at scale may conflict with Meta's terms; the prototype uses a manual, small sample.
- **Synthetic data** can make any model look good; the demo labels it, plants only plausible patterns, and reports holdout error honestly.

## 12. Design direction

Goal: looks like a serious B2B analytics product (think Linear, Vercel, Stripe, Plausible), not an AI template.

**References, checked to load on 13 Dec 2026, and what to take from each:**

1. **Linear, "How we redesigned the Linear UI"**: https://linear.app/now/how-we-redesigned-the-linear-ui
   Take: neutral interface where the accent colour is used sparingly (Linear says it cut back how much of its blue "chrome" the UI used), Inter Display for headings and Inter for body, tight sidebar hierarchy.
2. **Vercel Geist colours**: https://vercel.com/geist/colors
   Take: the step logic for every colour scale (100 to 300 backgrounds, 400 to 600 borders, 700 to 800 solid, 900 to 1000 text). Font: Geist Sans and Geist Mono (overview at https://vercel.com/geist).
3. **Radix Colors, "Understanding the scale"**: https://www.radix-ui.com/colors/docs/palette-composition/understanding-the-scale
   Take: the 12-step semantic scale (app background, subtle background, borders, solid, low and high contrast text) for success, warning and danger colours.
4. **shadcn/ui Blocks (dashboard-01, sidebar-07)**: https://ui.shadcn.com/blocks
   Take: the actual layout skeleton: collapsible icon sidebar, header with breadcrumb, KPI section cards, interactive area chart, data table.
5. **shadcn/ui Charts**: https://ui.shadcn.com/charts
   Take: chart components (Recharts) with consistent tooltips; use area, bar and line only.
6. **Tremor Blocks**: https://blocks.tremor.so/getting-started
   Take (visual reference only): KPI cards with deltas, bar lists, spark charts, filter bars, empty states.
7. **Mobbin, "What good dashboard design looks like"**: https://mobbin.com/blog/what-good-dashboard-design-looks-like
   Take: "Answer the so what before they have to ask", restraint (Plausible shows five stats and one chart), annotate charts with the conclusion.
8. **Plausible dashboard guided tour**: https://plausible.io/docs/guided-tour
   Take: one top graph with clickable metric tabs, breakdown panels below, click any row to filter.
9. **Refero, "Dashboard UI best practices"**: https://refero.design/p/dashboard-ui-best-practices/
   Take: top 3 or 4 KPIs only, line for trends, bar for comparisons, no pie charts, WCAG contrast.
10. **Browse for more real screens**: Mobbin modern dashboard screens (Amplitude, Mixpanel, Stripe, Supabase, Hex): https://mobbin.com/explore/web/screens/modern-dashboard-design (free login after a few screens); Untitled UI dashboard previews: https://untitledui.com/react/components/dashboards (previews free, code paid; use as visual reference only).

**Rules that keep it from looking like AI slop:**
- No purple or blue gradients, no glassmorphism, no glow, no emoji, no sparkle icons, no "AI-powered" badges.
- One accent colour, used only for the primary action and the selected state. Everything else is neutral grey.
- Numbers in tabular figures (monospace digits), right-aligned in tables.
- Every chart has a one-line conclusion above it, written as a sentence.
- Cards have a 1px border and no heavy shadows; radius 8px; 8px spacing grid.
- Real copy everywhere, no lorem ipsum, no "Unlock insights".
- A small persistent "Simulated data" badge in the header and on every chart built on simulated data.

## 13. Sources

- Spotnxt product and pricing: https://spotnxt.com
- Meta Ad Library, what is shown: https://transparency.meta.com/researchtools/ad-library-tools
- Meta Ad Library API reference (EU caveat): https://developers.facebook.com/docs/graph-api/reference/ads_archive/
- What the Ad Library API returns (third-party guide): https://www.shortsintel.com/guides/meta-ad-library-api
- Meta Insights API: https://developers.facebook.com/docs/marketing-api/insights
- Meta Insights breakdowns: https://developers.facebook.com/docs/marketing-api/insights/breakdowns
- TikTok Top Ads: https://ads.tiktok.com/help/article/top-ads
- TikTok Creative Center Top Ads one-pager: https://ads.tiktok.com/business/library/NA_Creative_Center_Top_Ads_One_Pager.pdf
- Top Ads region list incl. AE (scraper input schemas): https://apify.com/tidytools/tiktok-creative-top-ads/api/openapi and https://apify.com/xtech/tiktok-top-ads-scraper/api/openapi
- Google Ads Transparency: https://support.google.com/adspolicy/answer/13733850
- Kaggle Sales Conversion Optimization dataset: https://www.kaggle.com/datasets/loveall/clicks-conversion-tracking
- Foreplay: https://www.foreplay.co
- Motion: https://www.motionapp.com/
- Motion metrics guide: https://help.motionapp.com/en/articles/7730931-metrics-cheat-sheet
- Madgicx AI Marketer: https://madgicx.com/products/ai-marketer
- Triple Whale Moby Agents: https://www.triplewhale.com/moby-agents
- Meta Andromeda (ad retrieval and growing creative volume): https://engineering.fb.com/2024/12/02/production-engineering/meta-andromeda-advantage-automation-next-gen-personalized-ads-retrieval-engine/
- UAE e-commerce 2025 (EZDubai and Euromonitor): https://www.gulftoday.ae/business/2026/09/28/uae-e-commerce-market-size-reaches-dhs422-billion-in-2025
- DataReportal Digital 2026 UAE: https://datareportal.com/reports/digital-2026-united-arab-emirates
- Modest fashion spending, SGIE 2025/26: https://salaamgateway.com/story/sgie-report-2026-how-modest-wear-is-reserving-a-spot-in-mainstream-fashion
- Meta Ramadan research (2021 survey): https://communicateonline.me/news/meta-research-reveals-consumer-trends-behaviours-during-ramadan/
- Ramadan and Eid 2027 expected dates: https://www.khaleejtimes.com/uae/ramadan-eid-al-fitr-eid-al-adha-2027-likely-dates
- Dubai 2027 retail calendar: https://gulfnews.com/business/retail/dubai-unveils-2027-retail-calendar-with-19-festivals-and-events-1.500771435
- Design references: see Section 12.
