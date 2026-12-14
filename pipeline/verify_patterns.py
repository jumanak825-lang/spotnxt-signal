"""Diagnostic: verify the planted patterns landed in the intended range.
Not part of the shipped pipeline, used while tuning generate_data.py.
"""
import os
import pandas as pd

import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyse import breakeven_for

HERE = os.path.dirname(os.path.abspath(__file__))
SIM = os.path.join(os.path.dirname(HERE), "data", "simulated")

ads = pd.read_csv(os.path.join(SIM, "ads_daily.csv"), parse_dates=["date"])
cre = pd.read_csv(os.path.join(SIM, "creatives.csv"))
plan = pd.read_csv(os.path.join(SIM, "ad_plan.csv"))
df = ads.merge(cre, on="ad_id").merge(plan[["ad_id", "group"]], on="ad_id")

END = ads.date.max()
print(f"period {ads.date.min().date()} to {END.date()}  adsets={ads.adset_id.nunique()}")
print(f"account ROAS {ads.revenue_aed.sum()/ads.spend_aed.sum():.2f}x  "
      f"CPM {ads.spend_aed.sum()/ads.impressions.sum()*1000:.1f}  "
      f"CTR {ads.link_clicks.sum()/ads.impressions.sum()*100:.2f}%  "
      f"CVR {ads.purchases.sum()/ads.link_clicks.sum()*100:.2f}%  "
      f"AOV {ads.revenue_aed.sum()/ads.purchases.sum():.0f}")

print("\n[1] Arabic/bilingual UGC video + occasion hook vs English studio image")
a = df[(df.format == "ugc_video") & (df.language.isin(["ar", "bilingual"])) & (df.hook_type == "occasion")]
b = df[(df.format == "image") & (df.language == "en")]
ra = a.revenue_aed.sum() / a.spend_aed.sum()
rb = b.revenue_aed.sum() / b.spend_aed.sum()
print(f"    AR/bi UGC occasion ROAS {ra:.2f}x ({a.ad_id.nunique()} ads)   "
      f"EN image ROAS {rb:.2f}x ({b.ad_id.nunique()} ads)   ratio {ra/rb:.2f}x  [target ~1.4]")

print("\n[2] English studio-image ads below breakeven in last 14 days")
l14 = df[df.date > END - pd.Timedelta(days=14)]
g = l14.groupby("ad_id").agg(spend=("spend_aed", "sum"), rev=("revenue_aed", "sum"),
                             freq=("frequency", "max"), grp=("group", "first"),
                             fmt=("format", "first"), lang=("language", "first"),
                             disc=("discount_pct", "max"))
g["roas"] = g.rev / g.spend
# Flat 2.0 is only the full price bar. The app judges each ad against its own
# discount adjusted breakeven, so report both.
g["breakeven"] = [breakeven_for(x) for x in g.disc]
below = g[g.roas < 2.0]
below_own = g[g.roas < g.breakeven]
print(f"    ads live in last 14d: {len(g)}   below flat 2.0: {len(below)}  [target 6 to 8]")
print(f"    below their own discount adjusted breakeven: {len(below_own)}")
print(f"    of those, EN image: {len(below[(below.fmt=='image')&(below.lang=='en')])}")
print(f"    freq>3.5 in last 14d: {int((g.freq > 3.5).sum())}")
print(f"    wasted spend last 30d: AED "
      f"{df[df.date > END - pd.Timedelta(days=30)].groupby('ad_id').filter(lambda x: x.revenue_aed.sum()/x.spend_aed.sum() < 2.0).spend_aed.sum():,.0f}")

print("\n[3] discount above 30% vs 15 to 20% plus gift")
hi = df[df.discount_pct > 30]
mid = df[(df.discount_pct.between(15, 20)) & (df.offer_type == "gift")]
none = df[df.discount_pct == 0]
for name, s in [("disc >30%", hi), ("15-20% + gift", mid), ("no discount", none)]:
    if len(s):
        print(f"    {name:<16} ROAS {s.revenue_aed.sum()/s.spend_aed.sum():.2f}x   "
              f"CTR {s.link_clicks.sum()/s.impressions.sum()*100:.2f}%   "
              f"ads {s.ad_id.nunique()}")

print("\n[4] retargeting and lookalike: ROAS and spend share")
tot = ads.spend_aed.sum()
for aud, s in ads.groupby("audience_type"):
    print(f"    {aud:<12} ROAS {s.revenue_aed.sum()/s.spend_aed.sum():.2f}x   "
          f"spend share {s.spend_aed.sum()/tot*100:.1f}%")
low = ads[ads.audience_type.isin(["retargeting", "lookalike"])]
print(f"    retargeting+lookalike share {low.spend_aed.sum()/tot*100:.1f}%  [target <20]")

print("\n[5] reels hook rate for video")
vid = df[df.format.isin(["video", "ugc_video"])]
for plc, s in vid.groupby("placement"):
    print(f"    {plc:<8} hook rate {s.video_3s_views.sum()/s.impressions.sum()*100:.1f}%")

print("\n[driver underuse] spend share of AR/bi UGC video")
print(f"    AR/bi ugc_video share {df[(df.format=='ugc_video')&(df.language.isin(['ar','bilingual']))].spend_aed.sum()/tot*100:.1f}%  [target <20]")
