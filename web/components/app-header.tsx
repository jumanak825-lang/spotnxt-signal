"use client";

import { usePathname } from "next/navigation";

import { CompetitorSourceBadge, SimulatedBadge } from "@/components/data-badges";
import { navItemFor } from "@/components/nav";
import { ThemeToggle } from "@/components/theme-toggle";
import {
  Breadcrumb,
  BreadcrumbItem,
  BreadcrumbList,
  BreadcrumbPage,
  BreadcrumbSeparator,
} from "@/components/ui/breadcrumb";
import { Separator } from "@/components/ui/separator";
import { SidebarTrigger } from "@/components/ui/sidebar";
import { kpis } from "@/lib/data";
import { shortDate } from "@/lib/format";

export function AppHeader() {
  const pathname = usePathname();
  const current = navItemFor(pathname);

  return (
    <header className="sticky top-0 z-20 flex h-14 shrink-0 items-center gap-2 border-b border-border bg-card/85 px-3 backdrop-blur-sm sm:px-4">
      <SidebarTrigger className="-ml-1" />
      <Separator orientation="vertical" className="mr-1 !h-4" />

      <Breadcrumb className="min-w-0">
        <BreadcrumbList className="flex-nowrap">
          <BreadcrumbItem className="hidden sm:block">
            <span className="text-muted-foreground">Spotnxt Signal</span>
          </BreadcrumbItem>
          <BreadcrumbSeparator className="hidden sm:block" />
          <BreadcrumbItem className="min-w-0">
            <BreadcrumbPage className="truncate font-semibold">
              {current?.title ?? "Overview"}
            </BreadcrumbPage>
          </BreadcrumbItem>
        </BreadcrumbList>
      </Breadcrumb>

      <div className="ml-auto flex items-center gap-2">
        <span className="hidden text-xs text-muted-foreground xl:inline">
          Last {kpis.period.days} days to {shortDate(kpis.period.end)}
        </span>
        <CompetitorSourceBadge className="hidden lg:inline-flex" />
        <SimulatedBadge className="hidden md:inline-flex" />
        <SimulatedBadge className="md:hidden" compact />
        <ThemeToggle />
      </div>
    </header>
  );
}
