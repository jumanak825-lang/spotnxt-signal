"use client";

import Papa from "papaparse";
import { AlertCircle, Database, Upload, X } from "lucide-react";
import { useRef, useState } from "react";

import { ShareBars } from "@/components/charts/share-bars";
import { ChartCard, EmptyState } from "@/components/chart-card";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import {
  CsvError,
  pipelineView,
  viewFromCsv,
  type CompetitorView,
  type UploadResult,
} from "@/lib/competitor-view";
import { taxonomyLabel } from "@/lib/data";
import { count } from "@/lib/format";

const BUILT_IN = pipelineView();

export function CompetitorExplorer({ proxyNote }: { proxyNote: string }) {
  const [upload, setUpload] = useState<UploadResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const view: CompetitorView = upload?.view ?? BUILT_IN;

  function handleFile(file: File) {
    setError(null);
    Papa.parse<Record<string, string>>(file, {
      header: true,
      skipEmptyLines: "greedy",
      transformHeader: (h) => h.trim().toLowerCase(),
      complete: (result) => {
        try {
          setUpload(
            viewFromCsv(result.data, result.meta.fields ?? [], file.name),
          );
        } catch (err) {
          setUpload(null);
          setError(
            err instanceof CsvError
              ? err.message
              : `${file.name} could not be read as a CSV.`,
          );
        }
      },
      error: () => setError(`${file.name} could not be read as a CSV.`),
    });
  }

  return (
    <div className="space-y-4">
      {/* Source bar: which dataset is on screen, and how to swap it. */}
      <Card className="py-0">
        <CardContent className="flex flex-wrap items-center justify-between gap-3 px-4 py-3">
          <div className="flex min-w-0 items-start gap-2.5">
            <Database className="mt-0.5 size-4 shrink-0 text-muted-foreground" />
            <div className="min-w-0">
              <p className="text-[13px] font-medium">
                {view.sourceLabel}
                {view.fileName ? `: ${view.fileName}` : ""}
              </p>
              <p className="num mt-0.5 text-xs text-muted-foreground">
                {count(view.totalAds)} ads, {count(view.brandCount)} brands, median{" "}
                {count(view.medianDaysLive)} days live,{" "}
                {count(view.longRunningCount)} running 30 days or more
              </p>
            </div>
          </div>
          <div className="flex shrink-0 items-center gap-2">
            {upload ? (
              <Button
                variant="ghost"
                size="sm"
                onClick={() => {
                  setUpload(null);
                  setError(null);
                  if (inputRef.current) inputRef.current.value = "";
                }}
              >
                <X className="size-4" />
                Back to the pipeline set
              </Button>
            ) : null}
            <Button
              variant="outline"
              size="sm"
              onClick={() => inputRef.current?.click()}
            >
              <Upload className="size-4" />
              Upload a CSV
            </Button>
            <input
              ref={inputRef}
              type="file"
              accept=".csv,text/csv"
              className="sr-only"
              aria-label="Upload a competitor ads CSV"
              onChange={(e) => {
                const file = e.target.files?.[0];
                if (file) handleFile(file);
              }}
            />
          </div>
        </CardContent>
      </Card>

      {error ? (
        <Alert variant="destructive">
          <AlertCircle />
          <AlertTitle>That file could not be used</AlertTitle>
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      ) : null}

      {upload ? (
        <Alert>
          <AlertTitle>
            Read {count(upload.rowsRead)} rows, kept {count(upload.rowsKept)}
          </AlertTitle>
          <AlertDescription>
            <span className="block">
              {upload.dropped.length === 0
                ? "No rows were dropped."
                : `Dropped: ${upload.dropped.map((d) => `${d.rows} with ${d.reason}`).join(", ")}.`}
              {upload.view.untaggedCount > 0
                ? ` ${upload.view.untaggedCount} ${upload.view.untaggedCount === 1 ? "row is" : "rows are"} missing a format, language or offer tag and shown as untagged. Run the pipeline to fill them in.`
                : ""}
            </span>
            <span className="block">
              This file stays in the browser for this session. It is not uploaded
              anywhere and it does not change the action list.
            </span>
          </AlertDescription>
        </Alert>
      ) : null}

      {/* Shares: three dimensions of the same set, side by side. */}
      <div className="grid gap-4 lg:grid-cols-3">
        <ChartCard title="Language" conclusion="Share of competitor ads.">
          <ShareBars shares={view.shares.language} emphasis={["ar"]} />
        </ChartCard>
        <ChartCard title="Offer" conclusion="Share of competitor ads.">
          <ShareBars shares={view.shares.offer_type} />
        </ChartCard>
        <ChartCard title="Format" conclusion="Share of competitor ads.">
          <ShareBars shares={view.shares.format} emphasis={["ugc_video"]} />
        </ChartCard>
      </div>

      <ChartCard
        title="Longest running competitor ads"
        conclusion="An ad kept live for weeks is the closest thing to a profitability signal the Ad Library gives."
        caveat={proxyNote}
      >
        {view.longRunning.length === 0 ? (
          <EmptyState
            title="No ad has run 30 days yet"
            description="Longevity needs a month of history. Collect another snapshot and this table fills in."
          />
        ) : (
          <div className="overflow-x-auto rounded-md border">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead className="h-10 text-xs">Brand</TableHead>
                  {/* Days live is the one number in this table, and the whole
                      point of it, so it sits beside the brand and stays on
                      screen at narrow widths instead of scrolling away. */}
                  <TableHead className="h-10 text-right text-xs">Days live</TableHead>
                  <TableHead className="h-10 text-xs">Headline</TableHead>
                  <TableHead className="h-10 text-xs">Format</TableHead>
                  <TableHead className="h-10 text-xs">Language</TableHead>
                  <TableHead className="h-10 text-xs">Offer</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {view.longRunning.slice(0, 12).map((ad, i) => (
                  <TableRow key={`${ad.ad_library_id}-${i}`} className="h-10">
                    <TableCell className="whitespace-nowrap text-[13px] font-medium">
                      {ad.brand}
                    </TableCell>
                    <TableCell className="num text-right text-[13px]">
                      {count(ad.days_live)}
                    </TableCell>
                    <TableCell className="max-w-[320px] truncate text-[13px] text-muted-foreground">
                      {ad.headline}
                    </TableCell>
                    <TableCell className="whitespace-nowrap text-[13px]">
                      {taxonomyLabel(ad.format)}
                    </TableCell>
                    <TableCell className="whitespace-nowrap text-[13px]">
                      {taxonomyLabel(ad.language)}
                    </TableCell>
                    <TableCell className="whitespace-nowrap text-[13px]">
                      {taxonomyLabel(ad.offer_type)}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
        )}
      </ChartCard>
    </div>
  );
}
