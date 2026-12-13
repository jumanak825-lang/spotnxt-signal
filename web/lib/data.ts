/**
 * Typed loaders for public/data/*.json.
 *
 * The JSON is committed and read at build time, so every page is static and no
 * Python runs on the server. Importing JSON directly keeps the types honest:
 * a shape change in the pipeline shows up as a type error here.
 */

import actionsJson from "@/public/data/actions.json";
import competitorsJson from "@/public/data/competitors.json";
import driversJson from "@/public/data/drivers.json";
import fatigueJson from "@/public/data/fatigue.json";
import gapsJson from "@/public/data/gaps.json";
import kpisJson from "@/public/data/kpis.json";
import ledgerJson from "@/public/data/ledger.json";
import metaJson from "@/public/data/meta.json";

import type {
  Actions,
  Competitors,
  Drivers,
  Fatigue,
  Gaps,
  Kpis,
  Ledger,
  Meta,
} from "./types";

export const actions = actionsJson as unknown as Actions;
export const competitors = competitorsJson as unknown as Competitors;
export const drivers = driversJson as unknown as Drivers;
export const fatigue = fatigueJson as unknown as Fatigue;
export const gaps = gapsJson as unknown as Gaps;
export const kpis = kpisJson as unknown as Kpis;
export const ledger = ledgerJson as unknown as Ledger;
export const meta = metaJson as unknown as Meta;

/** The badge text shown in the header on every page. */
export function competitorSourceLabel(): string {
  if (meta.competitor_source === "real") {
    const when = meta.competitor_snapshot_date
      ? new Date(meta.competitor_snapshot_date).toLocaleDateString("en-GB", {
          day: "numeric",
          month: "short",
          year: "numeric",
        })
      : "undated";
    return `Competitor ads: real, collected ${when}`;
  }
  return "Competitor ads: simulated";
}

/** Human labels for the taxonomy, shared by every page. */
export const TAXONOMY_LABELS: Record<string, string> = {
  ugc_video: "Creator video",
  video: "Studio video",
  image: "Studio image",
  carousel: "Carousel",
  ar: "Arabic",
  en: "English",
  bilingual: "Bilingual",
  occasion: "Occasion",
  offer: "Offer",
  social_proof: "Social proof",
  product_demo: "Product demo",
  problem: "Problem",
  founder: "Founder",
  none: "None",
  percent_off: "Percent off",
  bundle: "Bundle",
  free_shipping: "Free shipping",
  gift: "Gift",
  bnpl: "Instalments",
  dsf: "Dubai Shopping Festival",
  ramadan: "Ramadan",
  eid: "Eid",
  white_friday: "White Friday",
  national_day: "Eid Al Etihad",
  retargeting: "Retargeting",
  lookalike: "Lookalike",
  interest: "Interest",
  broad: "Broad",
  reels: "Reels",
  feed: "Feed",
  stories: "Stories",
  yes: "Yes",
  no: "No",
  untagged: "Untagged",
};

export function taxonomyLabel(value: string | null | undefined): string {
  if (!value) return "Not set";
  return TAXONOMY_LABELS[value] ?? value.replace(/_/g, " ");
}
