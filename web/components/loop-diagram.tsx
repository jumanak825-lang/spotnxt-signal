import { ArrowRight, RotateCcw } from "lucide-react";

const STEPS: { n: number; title: string; body: string; output: string }[] = [
  {
    n: 1,
    title: "Collect",
    body: "Own performance daily from the Marketing API, competitor ads snapshotted weekly from the Ad Library, and the UAE retail calendar.",
    output: "ads_daily, competitor_ads, calendar",
  },
  {
    n: 2,
    title: "Structure",
    body: "Every creative, the brand's own and the competitors', is tagged against one fixed taxonomy: format, language, hook, offer, occasion. A human can correct a tag and the correction is kept.",
    output: "creatives",
  },
  {
    n: 3,
    title: "Detect",
    body: "Four detectors run on the structured data: creative drivers, ad fatigue, long running competitor ads, and market gaps.",
    output: "drivers, fatigue, competitors, gaps",
  },
  {
    n: 4,
    title: "Recommend",
    body: "Each detector output becomes an action with one score: expected AED impact, weighted by confidence and urgency.",
    output: "actions",
  },
  {
    n: 5,
    title: "Learn",
    body: "Accepted actions go to the ledger. After 14 days the measured change is compared with the forecast, and each action type's confidence follows its own hit rate.",
    output: "ledger, updated confidence",
  },
];

/**
 * The 5 step loop, built from boxes and arrows rather than an illustration.
 *
 * The last step feeds the first, which is the point of the product, so the
 * return path is drawn rather than implied.
 */
export function LoopDiagram() {
  return (
    <div>
      <ol className="grid gap-3 md:grid-cols-5">
        {STEPS.map((step, i) => (
          <li key={step.n} className="relative">
            <div className="h-full rounded-md border bg-card p-3">
              <div className="flex items-center gap-2">
                <span className="num flex size-5 items-center justify-center rounded-full bg-primary text-[11px] font-semibold text-primary-foreground">
                  {step.n}
                </span>
                <h3 className="text-sm font-semibold">{step.title}</h3>
              </div>
              <p className="mt-2 text-[13px] leading-snug text-muted-foreground">
                {step.body}
              </p>
              <p className="num mt-2.5 border-t pt-2 text-[11px] text-muted-foreground">
                {step.output}
              </p>
            </div>
            {i < STEPS.length - 1 ? (
              <ArrowRight
                className="absolute top-1/2 -right-3 hidden size-4 -translate-y-1/2 text-muted-foreground md:block"
                aria-hidden
              />
            ) : null}
          </li>
        ))}
      </ol>

      {/* The return path: step 5 changes what step 3 believes. */}
      <div className="mt-3 flex items-center gap-2 rounded-md border border-dashed px-3 py-2">
        <RotateCcw className="size-4 shrink-0 text-muted-foreground" aria-hidden />
        <p className="text-[13px] text-muted-foreground">
          Step 5 feeds step 3. Measured hit rates change how much the next round of
          actions is trusted, which is the only part of this that improves with time.
        </p>
      </div>
    </div>
  );
}
