// Owned by Ali (F7). Shared interface: contract section 6.5. Keep this signature:
// Adam embeds it on the admin site page for review before publishing.
// PR #2: KPI summary cards + counts-over-time chart (FR-25, FR-29).
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router";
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
import { LOCAL_TZ, WEEKDAYS } from "@/lib/time";

type Bucket = TimeSeries["bucket"];
type PeakHour = NonNullable<Summary["peak_hour"]>;
type ObjectClass = "person" | "bicycle" | "car" | "motorcycle" | "bus" | "truck";

interface ChartRow {
  label: string;
  hasData: boolean;
  vehicles: number | null;
  pedestrians: number | null;
}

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

const BUCKET_OPTIONS: { value: Bucket; label: string }[] = [
  { value: "15min", label: "15 min" },
  { value: "hour", label: "Hour" },
  { value: "day", label: "Day" },
];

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

function formatPeakHour(peak: PeakHour | null | undefined): string {
  if (!peak) return "—";
  const day = WEEKDAYS[peak.weekday] ?? "";
  return `${day} ${String(peak.hour).padStart(2, "0")}:00`;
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
        <CardTitle className="text-2xl">{value}</CardTitle>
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

  const dateRangeInvalid = Boolean(dateFrom && dateTo && dateFrom > dateTo);
  const queryEnabled = Number.isFinite(siteId) && siteId > 0 && !dateRangeInvalid;

  // Sorted so toggling classes off and back on reuses the same query cache entry.
  const classesParam =
    selectedClasses.length === ALL_CLASSES.length
      ? undefined
      : [...selectedClasses].sort().join(",");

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
    queryKey: ["dashboard", "timeseries", siteId, dateFrom, dateTo, bucket, classesParam ?? "all"],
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

  const showVehicles = selectedClasses.some((c) => c !== "person");
  const showPedestrians = selectedClasses.includes("person");

  const chartData: ChartRow[] = (timeseriesQuery.data?.points ?? []).map((pt) => {
    const counts = pt.counts;
    if (!pt.has_data || !counts) {
      return {
        label: formatBucketLabel(pt.start, bucket),
        hasData: false,
        vehicles: null,
        pedestrians: null,
      };
    }
    const vehicles = selectedClasses
      .filter((c) => c !== "person")
      .reduce((sum, c) => sum + (counts[c] ?? 0), 0);
    return {
      label: formatBucketLabel(pt.start, bucket),
      hasData: true,
      vehicles: showVehicles ? vehicles : null,
      pedestrians: showPedestrians ? (counts.person ?? 0) : null,
    };
  });

  const summary = summaryQuery.data;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="space-y-1">
          <Link
            to="/dashboard"
            className="inline-flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground"
          >
            <ArrowLeft className="h-4 w-4" />
            Back to sites
          </Link>
          <h1 className="text-2xl font-semibold tracking-tight">
            Site #{siteId}
          </h1>
          <p className="text-sm text-muted-foreground">
            All dates and hours are shown in Amman time ({LOCAL_TZ}).
          </p>
        </div>

        <div className="flex flex-wrap items-end gap-3">
          <div className="space-y-1">
            <Label htmlFor="dashboard-from" className="text-xs">
              From
            </Label>
            <Input
              id="dashboard-from"
              type="date"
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

      {dateRangeInvalid && (
        <Card className="border-amber-300 bg-amber-50">
          <CardContent className="py-3 text-sm text-amber-900">
            The &ldquo;From&rdquo; date must be on or before the &ldquo;To&rdquo; date.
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
                <CardTitle className="text-2xl text-muted-foreground">—</CardTitle>
              </CardHeader>
            </Card>
          ))}
        </div>
      ) : summary ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <KpiCard
            title="Total vehicles"
            value={summary.total_vehicles.toLocaleString()}
          />
          <KpiCard
            title="Total pedestrians"
            value={summary.total_pedestrians.toLocaleString()}
          />
          <KpiCard
            title="Reachable share"
            value={formatShare(summary.reachable_share)}
            hint="Crossings heading toward this site"
          />
          <KpiCard
            title="Days of data"
            value={summary.days_of_data.toLocaleString()}
            hint="Local days with processed video"
          />
          <KpiCard
            title="Peak hour"
            value={formatPeakHour(summary.peak_hour)}
            hint={
              summary.peak_hour
                ? `Avg ${summary.peak_hour.avg_count.toLocaleString()} crossings`
                : "No data"
            }
          />
          <KpiCard
            title="Busiest weekday"
            value={
              summary.busiest_weekday
                ? (WEEKDAYS[summary.busiest_weekday.weekday] ?? "—")
                : "—"
            }
            hint={
              summary.busiest_weekday
                ? `Avg ${summary.busiest_weekday.avg_count.toLocaleString()} crossings`
                : "No data"
            }
          />
          <KpiCard
            title="Vehicle stops"
            value={summary.vehicle_stops.toLocaleString()}
          />
          <KpiCard
            title="Pedestrian lingers"
            value={summary.pedestrian_lingers.toLocaleString()}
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
                              {showVehicles && (
                                <p className="text-blue-700">
                                  Vehicles: {row.vehicles?.toLocaleString() ?? "—"}
                                </p>
                              )}
                              {showPedestrians && (
                                <p className="text-emerald-700">
                                  Pedestrians: {row.pedestrians?.toLocaleString() ?? "—"}
                                </p>
                              )}
                            </div>
                          )}
                        </div>
                      );
                    }}
                  />
                  <Legend />
                  {showVehicles && (
                    <Line
                      type="monotone"
                      dataKey="vehicles"
                      name="Vehicles"
                      stroke="#1d4ed8"
                      strokeWidth={2}
                      dot={{ r: bucket === "15min" ? 2 : 3 }}
                      connectNulls={false}
                    />
                  )}
                  {showPedestrians && (
                    <Line
                      type="monotone"
                      dataKey="pedestrians"
                      name="Pedestrians"
                      stroke="#047857"
                      strokeWidth={2}
                      dot={{ r: bucket === "15min" ? 2 : 3 }}
                      connectNulls={false}
                    />
                  )}
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}