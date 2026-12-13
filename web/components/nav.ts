import {
  Film,
  History,
  LayoutDashboard,
  ListChecks,
  Radar,
  SlidersHorizontal,
  Workflow,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";

export interface NavItem {
  title: string;
  shortTitle: string;
  href: string;
  icon: LucideIcon;
  description: string;
}

export const NAV_ITEMS: NavItem[] = [
  {
    title: "Overview",
    shortTitle: "Overview",
    href: "/",
    icon: LayoutDashboard,
    description: "What last month cost and what is at stake",
  },
  {
    title: "Action Plan",
    shortTitle: "Actions",
    href: "/actions",
    icon: ListChecks,
    description: "The ranked queue, with AED impact and evidence",
  },
  {
    title: "Creative Intelligence",
    shortTitle: "Creative",
    href: "/creative",
    icon: Film,
    description: "Which creative features drive ROAS, and which ads are tired",
  },
  {
    title: "Competitor Radar",
    shortTitle: "Competitors",
    href: "/competitors",
    icon: Radar,
    description: "What UAE competitors are running, and where the gaps are",
  },
  {
    title: "Impact Simulator",
    shortTitle: "Simulator",
    href: "/simulator",
    icon: SlidersHorizontal,
    description: "Toggle actions and watch the monthly totals move",
  },
  {
    title: "Learning Loop",
    shortTitle: "Ledger",
    href: "/ledger",
    icon: History,
    description: "Forecast against measured, and the hit rate per action type",
  },
  {
    title: "Architecture",
    shortTitle: "Architecture",
    href: "/architecture",
    icon: Workflow,
    description: "How the loop works, and what is real against what is simulated",
  },
];

export function navItemFor(pathname: string): NavItem | undefined {
  return NAV_ITEMS.find((item) => item.href === pathname);
}
