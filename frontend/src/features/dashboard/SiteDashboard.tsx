// Owned by Ali (F7). Shared interface: contract section 6.5. Keep this signature:
// Adam embeds it on the admin site page for review before publishing.
// PR #2: KPI summary cards + counts-over-time chart (FR-25, FR-29).
import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import {
  dashboardGetSummary,
  dashboardGetTimeseries,
  type Summary,
  type TimeSeries,
} from "@/client";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { errorMessage } from "@/lib/api";
import { LOCAL_TZ } from "@/lib/time";

type Bucket = TimeSeries["bucket"];
type PeakHour = NonNullable<Summary["peak_hour"]>;
type ObjectClass = "person" | "bicycle" | "car" | "motorcycle" | "bus" | "truck";

type ChartRow = {
  label: string;
  hasData: boolean;
} & Record<ObjectClass, number | null>;

const MIN_YEAR = 2000;
const MAX_YEAR = 2100;
const MIN_DATE = `${MIN_YEAR}-01-01`;
const MAX_DATE = `${MAX_YEAR}-12-31`;
const MAX_RANGE_DAYS = 366;
const ISO_DATE_RE = /^\d{4}-\d{2}-\d{2}$/;

const FULL_WEEKDAYS = [
  "Monday",
  "Tuesday",
  "Wednesday",
  "Thursday",
  "Friday",
  "Saturday",
  "Sunday",
] as const;

const ALL_CLASSES: ObjectClass[] = [
  "person",
  "car",
  "motorcycle",
  "bus",
  "truck",
  "bicycle",
];

const CLASS_LABEL: Record<ObjectClass, string> = {
  person: "Person",
  car: "Car",
  motorcycle: "Motorcycle",
  bus: "Bus",
  truck: "Truck",
  bicycle: "Bicycle",
};

const CLASS_COLOR: Record<ObjectClass, string> = {
  person: "#047857",
  car: "#1d4ed8",
  motorcycle: "#d97706",
  bus: "#7c3aed",
  truck: "#dc2626",
  bicycle: "#0891b2",
};

const BUCKET_OPTIONS: { value: Bucket; label: string }[] = [
  { value: "15min", label: "15 min" },
  { value: "hour", label: "Hour" },
  { value: "day", label: "Day" },
];

function parseCompleteDate(value: string): Date | null {
  if (!ISO_DATE_RE.test(value)) return null;
  const [y, m, d] = value.split("-").map(Number);
  if (y < MIN_YEAR || y > MAX_YEAR || m < 1 || m > 12 || d < 1 || d > 31) {
    return null;
  }
  const utc = new Date(Date.UTC(y, m - 1, d));
  if (
    utc.getUTCFullYear() !== y ||
    utc.getUTCMonth() !== m - 1 ||
    utc.getUTCDate() !== d
  ) {
    return null;
  }
  return utc;
}

function formatBucketLabel(iso: string, bucket: Bucket): string {
  const dt = new Date(iso);
  if (bucket === "day") {
    return new Intl.DateTimeFormat("en-GB", {
      timeZone: LOCAL_TZ,
      day: "numeric",
      month: "short",
    }).format(dt);
  }
  return new Intl.DateTimeFormat("en-GB", {
    timeZone: LOCAL_TZ,
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).format(dt);
}

function formatShare(share: number | null | undefined): string {
  return share == null ? "—" : `${Math.round(share * 100)}%`;
}

function formatPeakHour(peak: PeakHour): string {
  const day = FULL_WEEKDAYS[peak.weekday] ?? "";
  const start = String(peak.hour).padStart(2, "0");
  const end = String((peak.hour + 1) % 24).padStart(2, "0");
  return `${day} ${start}:00–${end}:00`;
}

function KpiCard({
  title,
  value,
  hint,
}: {
  title: string;
  value: string;
  hint?: string;
}) {
  return (
    <Card>
      <CardHeader className="pb-2">
        <CardDescription>{title}</CardDescription>
        <CardTitle className="text-xl">{value}</CardTitle>
      </CardHeader>
      {hint && (
        <CardContent className="pt-0 text-xs text-muted-foreground">
          {hint}
        </CardContent>
      )}
    </Card>
  );
}

export function SiteDashboard({ siteId }: { siteId: number }) {
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [bucket, setBucket] = useState<Bucket>("hour");
  const [selectedClasses, setSelectedClasses] = useState<ObjectClass[]>(ALL_CLASSES);

  const parsedFrom = dateFrom ? parseCompleteDate(dateFrom) : null;
  const parsedTo = dateTo ? parseCompleteDate(dateTo) : null;
  const fromInvalid = dateFrom !== "" && parsedFrom === null;
  const toInvalid = dateTo !== "" && parsedTo === null;
  const dateRangeInvalid = Boolean(parsedFrom && parsedTo && dateFrom > dateTo);
  const rangeDays =
    parsedFrom && parsedTo
      ? Math.floor((parsedTo.getTime() - parsedFrom.getTime()) / 86_400_000) + 1
      : null;
  const dateRangeTooLong = rangeDays !== null && rangeDays > MAX_RANGE_DAYS;

  const queryEnabled =
    Number.isFinite(siteId) &&
    siteId > 0 &&
    !fromInvalid &&
    !toInvalid &&
    !dateRangeInvalid &&
    !dateRangeTooLong;

  // Preserve a consistent legend/tooltip order regardless of toggle sequence.
  const orderedSelected = ALL_CLASSES.filter((c) => selectedClasses.includes(c));
  const classesParam =
    orderedSelected.length === ALL_CLASSES.length
      ? undefined
      : [...orderedSelected].sort().join(",");

  const summaryQuery = useQuery({
    queryKey: ["dashboard", "summary", siteId, dateFrom, dateTo],
    enabled: queryEnabled,
    queryFn: async () => {
      const { data } = await dashboardGetSummary({
        path: { site_id: siteId },
        query: {
          from: dateFrom || undefined,
          to: dateTo || undefined,
        },
        throwOnError: true,
      });
      return data;
    },
  });

  const timeseriesQuery = useQuery({
    queryKey: [
      "dashboard",
      "timeseries",
      siteId,
      dateFrom,
      dateTo,
      bucket,
      classesParam ?? "all",
    ],
    enabled: queryEnabled,
    queryFn: async () => {
      const { data } = await dashboardGetTimeseries({
        path: { site_id: siteId },
        query: {
          from: dateFrom || undefined,
          to: dateTo || undefined,
          bucket,
          classes: classesParam,
        },
        throwOnError: true,
      });
      return data;
    },
  });

  const toggleClass = (cls: ObjectClass) => {
    setSelectedClasses((prev) => {
      if (prev.includes(cls)) {
        // Keep at least one class selected so the chart is never silently blank.
        return prev.length === 1 ? prev : prev.filter((c) => c !== cls);
      }
      return [...prev, cls];
    });
  };

  const chartData: ChartRow[] = (timeseriesQuery.data?.points ?? []).map((pt) => {
    const counts = pt.counts;
    const label = formatBucketLabel(pt.start, bucket);
    if (!pt.has_data || !counts) {
      return {
        label,
        hasData: false,
        person: null,
        bicycle: null,
        car: null,
        motorcycle: null,
        bus: null,
        truck: null,
      };
    }
    return {
      label,
      hasData: true,
      person: selectedClasses.includes("person") ? (counts.person ?? 0) : null,
      bicycle: selectedClasses.includes("bicycle") ? (counts.bicycle ?? 0) : null,
      car: selectedClasses.includes("car") ? (counts.car ?? 0) : null,
      motorcycle: selectedClasses.includes("motorcycle") ? (counts.motorcycle ?? 0) : null,
      bus: selectedClasses.includes("bus") ? (counts.bus ?? 0) : null,
      truck: selectedClasses.includes("truck") ? (counts.truck ?? 0) : null,
    };
  });

  const dateErrorMessage =
    fromInvalid || toInvalid
      ? `Enter complete dates between ${MIN_DATE} and ${MAX_DATE}.`
      : dateRangeInvalid
        ? "The “From” date must be on or before the “To” date."
        : dateRangeTooLong
          ? `Date range cannot exceed ${MAX_RANGE_DAYS} days.`
          : null;

  const summary = summaryQuery.data;
  const hasData = Boolean(summary && summary.days_of_data > 0);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <p className="text-sm text-muted-foreground">
          All dates and hours are shown in Amman time ({LOCAL_TZ}).
        </p>

        <div className="flex flex-wrap items-end gap-3">
          <div className="space-y-1">
            <Label htmlFor="dashboard-from" className="text-xs">
              From
            </Label>
            <Input
              id="dashboard-from"
              type="date"
              min={MIN_DATE}
              max={MAX_DATE}
              value={dateFrom}
              onChange={(e) => setDateFrom(e.target.value)}
              className="w-40"
            />
          </div>
          <div className="space-y-1">
            <Label htmlFor="dashboard-to" className="text-xs">
              To
            </Label>
            <Input
              id="dashboard-to"
              type="date"
              min={MIN_DATE}
              max={MAX_DATE}
              value={dateTo}
              onChange={(e) => setDateTo(e.target.value)}
              className="w-40"
            />
          </div>
          {(dateFrom || dateTo) && (
            <Button
              size="sm"
              variant="outline"
              onClick={() => {
                setDateFrom("");
                setDateTo("");
              }}
            >
              Clear dates
            </Button>
          )}
        </div>
      </div>

      {dateErrorMessage && (
        <Card className="border-amber-300 bg-amber-50">
          <CardContent className="py-3 text-sm text-amber-900">
            {dateErrorMessage}
          </CardContent>
        </Card>
      )}

      {summaryQuery.isError ? (
        <Card className="border-red-200 bg-red-50">
          <CardContent className="flex flex-wrap items-center justify-between gap-3 py-4 text-sm text-red-800">
            <span>{errorMessage(summaryQuery.error)}</span>
            <Button size="sm" variant="outline" onClick={() => summaryQuery.refetch()}>
              Retry
            </Button>
          </CardContent>
        </Card>
      ) : summaryQuery.isPending && queryEnabled ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {Array.from({ length: 8 }).map((_, i) => (
            <Card key={i}>
              <CardHeader className="pb-2">
                <CardDescription>Loading…</CardDescription>
                <CardTitle className="text-xl text-muted-foreground">—</CardTitle>
              </CardHeader>
            </Card>
          ))}
        </div>
      ) : summary ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <KpiCard
            title="Total vehicles"
            value={hasData ? summary.total_vehicles.toLocaleString() : "No data"}
          />
          <KpiCard
            title="Total pedestrians"
            value={hasData ? summary.total_pedestrians.toLocaleString() : "No data"}
          />
          <KpiCard
            title="Reachable share"
            value={hasData ? formatShare(summary.reachable_share) : "No data"}
            hint="Traffic on this site's side of the road"
          />
          <KpiCard
            title="Days of data"
            value={summary.days_of_data.toLocaleString()}
            hint="Local days with processed video"
          />
          <KpiCard
            title="Peak hour"
            value={
              !hasData ? "No data" : summary.peak_hour ? formatPeakHour(summary.peak_hour) : "—"
            }
            hint={
              !hasData
                ? undefined
                : summary.peak_hour
                  ? `Avg ${summary.peak_hour.avg_count.toLocaleString()} crossings`
                  : "No crossings recorded"
            }
          />
          <KpiCard
            title="Busiest weekday"
            value={
              !hasData
                ? "No data"
                : summary.busiest_weekday
                  ? (FULL_WEEKDAYS[summary.busiest_weekday.weekday] ?? "—")
                  : "—"
            }
            hint={
              !hasData
                ? undefined
                : summary.busiest_weekday
                  ? `Avg ${summary.busiest_weekday.avg_count.toLocaleString()} crossings`
                  : "No crossings recorded"
            }
          />
          <KpiCard
            title="Vehicle stops"
            value={hasData ? summary.vehicle_stops.toLocaleString() : "No data"}
          />
          <KpiCard
            title="Pedestrian lingers"
            value={hasData ? summary.pedestrian_lingers.toLocaleString() : "No data"}
          />
        </div>
      ) : null}

      <Card>
        <CardHeader className="space-y-4">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <CardTitle>Counts over time</CardTitle>
              <CardDescription>
                Gaps mean no processed video covered that interval (shown as No data, never 0).
              </CardDescription>
            </div>

            <div className="flex items-center gap-1">
              {BUCKET_OPTIONS.map((opt) => (
                <Button
                  key={opt.value}
                  size="sm"
                  variant={bucket === opt.value ? "default" : "outline"}
                  onClick={() => setBucket(opt.value)}
                >
                  {opt.label}
                </Button>
              ))}
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {ALL_CLASSES.map((cls) => {
              const active = selectedClasses.includes(cls);
              return (
                <Button
                  key={cls}
                  size="sm"
                  variant={active ? "default" : "outline"}
                  onClick={() => toggleClass(cls)}
                >
                  <span
                    className="mr-1.5 inline-block h-2 w-2 rounded-full border border-white/50"
                    style={{ backgroundColor: CLASS_COLOR[cls] }}
                  />
                  {CLASS_LABEL[cls]}
                </Button>
              );
            })}
          </div>
        </CardHeader>

        <CardContent>
          {timeseriesQuery.isError ? (
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-red-200 bg-red-50 px-4 py-6 text-sm text-red-800">
              <span>{errorMessage(timeseriesQuery.error)}</span>
              <Button size="sm" variant="outline" onClick={() => timeseriesQuery.refetch()}>
                Retry
              </Button>
            </div>
          ) : timeseriesQuery.isPending && queryEnabled ? (
            <div className="flex h-80 items-center justify-center text-sm text-muted-foreground">
              Loading time series…
            </div>
          ) : chartData.length === 0 ? (
            <div className="flex h-80 items-center justify-center text-sm text-muted-foreground">
              No processed data for the selected date range.
            </div>
          ) : (
            <div className="h-80 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={chartData} margin={{ top: 8, right: 16, left: 0, bottom: 8 }}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="label" tick={{ fontSize: 12 }} minTickGap={32} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                  <Tooltip
                    content={({ active, payload }) => {
                      if (!active || !payload?.length) return null;
                      const row = payload[0]?.payload as ChartRow | undefined;
                      if (!row) return null;
                      return (
                        <div className="rounded-lg border bg-background px-3 py-2 text-xs shadow-sm">
                          <p className="mb-1 font-medium">{row.label}</p>
                          {!row.hasData ? (
                            <p className="text-muted-foreground">No data</p>
                          ) : (
                            <div className="space-y-0.5">
                              {orderedSelected.map((cls) => (
                                <p key={cls} style={{ color: CLASS_COLOR[cls] }}>
                                  {CLASS_LABEL[cls]}: {row[cls]?.toLocaleString() ?? "—"}
                                </p>
                              ))}
                            </div>
                          )}
                        </div>
                      );
                    }}
                  />
                  <Legend />
                  {orderedSelected.map((cls) => (
                    <Line
                      key={cls}
                      type="monotone"
                      dataKey={cls}
                      name={CLASS_LABEL[cls]}
                      stroke={CLASS_COLOR[cls]}
                      strokeWidth={2}
                      dot={{ r: bucket === "15min" ? 2 : 3 }}
                      connectNulls={false}
                    />
                  ))}
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}