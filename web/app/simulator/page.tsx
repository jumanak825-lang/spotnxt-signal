import type { Metadata } from "next";

import { SimulatedBadge } from "@/components/data-badges";
import { PageHeader } from "@/components/page-header";
import { Simulator } from "@/components/simulator/simulator";

export const metadata: Metadata = {
  title: "Impact Simulator",
};

export default function SimulatorPage() {
  return (
    <>
      <PageHeader
        title="Impact Simulator"
        description="Pick the actions worth doing and see what next month looks like if they land. Accepted actions from the Action Plan are selected to start with."
        actions={<SimulatedBadge />}
      />
      <Simulator />
    </>
  );
}
