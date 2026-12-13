import { ActionList } from "@/components/actions/action-list";
import { PageHeader } from "@/components/page-header";
import { SimulatedBadge } from "@/components/data-badges";
import { actions, ledger } from "@/lib/data";

export const metadata = { title: "Action Plan | Spotnxt Signal" };

export default function ActionsPage() {
  return (
    <>
      <PageHeader
        title="Action Plan"
        description={`Every detector output scored the same way: ${actions.score_formula}. Accepting or dismissing is a local note, nothing is applied to an ad account.`}
        actions={<SimulatedBadge />}
      />

      <ActionList data={actions} />

      <section className="mt-8 grid gap-4 lg:grid-cols-2">
        <div className="rounded-md border px-4 py-3.5">
          <h2 className="text-[13px] font-semibold">Guardrails</h2>
          <ul className="mt-2 space-y-1.5">
            {actions.guardrails.map((g) => (
              <li
                key={g}
                className="flex gap-2 text-[13px] leading-relaxed text-muted-foreground"
              >
                <span aria-hidden className="mt-2 size-1 shrink-0 rounded-full bg-border" />
                {g}
              </li>
            ))}
          </ul>
        </div>

        <div className="rounded-md border px-4 py-3.5">
          <h2 className="text-[13px] font-semibold">How confidence is set</h2>
          <p className="mt-2 text-[13px] leading-relaxed text-muted-foreground">
            Confidence combines three things: how much spend and how many purchases sit
            behind the estimate, the driver model&apos;s error on its holdout, and how
            often this action type has landed within band before. The ledger has{" "}
            {ledger.summary.measured_count} measured actions so far, with a median
            absolute forecast error of {ledger.summary.median_abs_error_pct}%.
          </p>
          <p className="mt-2 text-[13px] leading-relaxed text-muted-foreground">
            Weights: high {actions.confidence_weights.high}, medium{" "}
            {actions.confidence_weights.medium}, low {actions.confidence_weights.low}.
            A low confidence action is not a bad idea, it is one the data cannot yet
            stand behind.
          </p>
        </div>
      </section>
    </>
  );
}
