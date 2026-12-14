import { actions as actionsData, kpis } from "@/lib/data";
import type { Action } from "@/lib/types";

/** The cap the pipeline used when it sized every budget move. */
export const PIPELINE_MOVE_CAP_PCT = 20;

export interface Baseline {
  days: number;
  spend: number;
  revenue: number;
  roas: number;
  purchases: number;
  newCustomers: number;
  wastedSpend: number;
  cpa: number;
  aov: number;
  newCustomerRate: number;
}

export function baseline(): Baseline {
  const card = (key: string) =>
    kpis.cards.find((c) => c.key === key)?.value ?? 0;
  const spend = card("spend");
  const revenue = kpis.secondary.revenue_aed;
  const purchases = kpis.secondary.purchases;

  return {
    days: kpis.period.days,
    spend,
    revenue,
    roas: card("roas"),
    purchases,
    newCustomers: kpis.secondary.new_customers,
    wastedSpend: card("wasted_spend"),
    cpa: card("cpa"),
    aov: purchases > 0 ? revenue / purchases : 0,
    newCustomerRate: purchases > 0 ? kpis.secondary.new_customers / purchases : 0,
  };
}

export interface SimResult {
  selected: Action[];
  /** Sum of the selected actions' own impact figures, the headline number. */
  impactPoint: number;
  impactLow: number;
  impactHigh: number;
  /** Contribution margin a month, split by where it comes from. */
  marginFromGrowth: number;
  marginFromSaving: number;
  /** Gross revenue the growth actions move. Never added to a margin figure. */
  grossRevenueImpact: number;
  after: {
    spend: number;
    revenue: number;
    roas: number;
    purchases: number;
    newCustomers: number;
    wastedSpend: number;
    cpa: number;
  };
  /** Per action, after the budget move cap is applied. */
  scaled: {
    action: Action;
    point: number;
    low: number;
    high: number;
    grossRevenue: number;
  }[];
}

/**
 * Projects one month on the brand's own last 30 days, with the selected
 * actions applied.
 *
 * Two rules keep this honest and keep the totals equal to the action list:
 *
 * 1. Every figure starts from an action's own impact estimate. Nothing is
 *    re-derived here, so the simulator can never disagree with the Action Plan.
 * 2. Budget is moved, never added, so spend is flat. Pausing an ad frees its
 *    spend and that spend goes back into the account, which is exactly what
 *    each action's formula already assumed.
 *
 * The budget move cap scales only the budget shift actions, whose impact is
 * linear in the amount moved: the pipeline sized them at 20% of the source ad
 * set, so half that cap is half the move and half the gain.
 */
export function simulate(
  selectedIds: Set<string>,
  moveCapPct: number = PIPELINE_MOVE_CAP_PCT,
): SimResult {
  const base = baseline();
  const scale = moveCapPct / PIPELINE_MOVE_CAP_PCT;

  // An action with no AED estimate cannot move a projection, so it never
  // enters the simulation, even if its id survives in saved selections.
  const selected = actionsData.actions.filter(
    (a) => selectedIds.has(a.id) && a.impact_estimated,
  );

  const scaled = selected.map((action) => {
    const f = action.type === "shift_budget" ? scale : 1;
    return {
      action,
      point: action.impact_point_aed * f,
      low: action.impact_low_aed * f,
      high: action.impact_high_aed * f,
      grossRevenue: action.impact_revenue_aed * f,
    };
  });

  const sum = (pick: (s: (typeof scaled)[number]) => number) =>
    scaled.reduce((t, s) => t + pick(s), 0);

  // Every action's point figure is contribution margin a month, so these add up.
  const impactPoint = sum((s) => s.point);
  const marginFromGrowth = sum((s) => (s.action.metric === "revenue" ? s.point : 0));
  const marginFromSaving = sum((s) => (s.action.metric === "saving" ? s.point : 0));
  // Projected revenue and purchases move with GROSS revenue, not with margin.
  // Adding a margin figure to a revenue line was the unit error this fixes.
  const grossRevenueImpact = sum((s) => s.grossRevenue);

  // Spend freed by pausing fatigued ads: it leaves the wasted bucket.
  const freedSpend = scaled.reduce((t, s) => {
    if (s.action.type !== "pause_fatigued") return t;
    const spend = Number(s.action.evidence.next_30_day_spend_aed ?? 0);
    return t + spend;
  }, 0);

  const addedPurchases = base.aov > 0 ? grossRevenueImpact / base.aov : 0;
  const purchases = base.purchases + addedPurchases;
  const revenue = base.revenue + grossRevenueImpact;

  return {
    selected,
    impactPoint,
    impactLow: sum((s) => s.low),
    impactHigh: sum((s) => s.high),
    marginFromGrowth,
    marginFromSaving,
    grossRevenueImpact,
    after: {
      spend: base.spend,
      revenue,
      roas: base.spend > 0 ? revenue / base.spend : 0,
      purchases,
      newCustomers: base.newCustomers + addedPurchases * base.newCustomerRate,
      wastedSpend: Math.max(0, base.wastedSpend - freedSpend),
      cpa: purchases > 0 ? base.spend / purchases : 0,
    },
    scaled,
  };
}
