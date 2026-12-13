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

/**
 * The static export writes each route's RSC payload to a path that Next's
 * prefetch does not ask for, so prefetching there only produces 404s in the
 * console. On a Node host, where prefetch works, this stays on.
 */
export const PREFETCH =
  process.env.NEXT_PUBLIC_STATIC_EXPORT === "true" ? false : undefined;

/**
 * Drops a trailing slash, so that "/actions/" matches "/actions".
 *
 * The GitHub Pages build exports every route as a directory with an
 * index.html, which means the browser's path carries a trailing slash that the
 * hrefs here do not have.
 */
export function normalisePath(pathname: string): string {
  return pathname.length > 1 && pathname.endsWith("/")
    ? pathname.slice(0, -1)
    : pathname;
}

export function navItemFor(pathname: string): NavItem | undefined {
  const path = normalisePath(pathname);
  return NAV_ITEMS.find((item) => item.href === path);
}
