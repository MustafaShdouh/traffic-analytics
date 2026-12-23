// Owned by Ali (F7). Route: /dashboard. One card per site (GET /dashboard/sites).
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, CalendarDays } from "lucide-react";
import { Link } from "react-router";

import { dashboardListSites, type DashboardSite } from "@/client";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { errorMessage } from "@/lib/api";
import { formatDate } from "@/lib/time";

const STATUS_STYLE: Record<DashboardSite["status"], string> = {
  published: "bg-emerald-100 text-emerald-800",
  draft: "bg-slate-100 text-slate-700",
  unpublished: "bg-amber-100 text-amber-800",
};

const STATUS_LABEL: Record<DashboardSite["status"], string> = {
  published: "Published",
  draft: "Draft",
  unpublished: "Unpublished",
};

export function DashboardHomePage() {
  const {
    data: sites = [],
    isLoading,
    isError,
    error,
    refetch,
  } = useQuery({
    queryKey: ["dashboard", "sites"],
    queryFn: async () => {
      const { data, error: apiError } = await dashboardListSites();
      if (apiError) throw apiError;
      return data ?? [];
    },
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Sites</h1>
        <p className="text-sm text-muted-foreground">
          Choose a location to view traffic counts, peak hours, and stops.
        </p>
      </div>

      {isLoading && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3].map((n) => (
            <div key={n} className="h-36 animate-pulse rounded-xl bg-muted" />
          ))}
        </div>
      )}

      {isError && (
        <Card>
          <CardContent className="flex items-center justify-between gap-4 py-6">
            <p className="text-sm text-destructive">
              {errorMessage(error, "Could not load sites.")}
            </p>
            <Button variant="outline" size="sm" onClick={() => refetch()}>
              Try again
            </Button>
          </CardContent>
        </Card>
      )}

      {!isLoading && !isError && sites.length === 0 && (
        <Card>
          <CardContent className="py-10 text-center text-sm text-muted-foreground">
            No sites available yet.
          </CardContent>
        </Card>
      )}

      {!isLoading && !isError && sites.length > 0 && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {sites.map((site) => (
            <Link
              key={site.id}
              to={`/dashboard/sites/${site.id}`}
              className="group block rounded-xl focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
            >
              <Card className="h-full transition-colors group-hover:border-foreground/30">
                <CardHeader className="space-y-2">
                  <div className="flex items-start justify-between gap-2">
                    <CardTitle className="text-lg">{site.name}</CardTitle>
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${STATUS_STYLE[site.status]}`}
                    >
                      {STATUS_LABEL[site.status]}
                    </span>
                  </div>
                  <CardDescription>
                    {site.client_name} ·{" "}
                    <span className="capitalize">{site.business_type}</span>
                  </CardDescription>
                </CardHeader>

                <CardContent className="flex items-end justify-between gap-2 pt-0">
                  <div className="flex items-center gap-2 text-sm text-muted-foreground">
                    <CalendarDays className="h-4 w-4 shrink-0" />
                    {site.days_of_data > 0 && site.data_from && site.data_to ? (
                      <span>
                        {formatDate(site.data_from)} – {formatDate(site.data_to)} (
                        {site.days_of_data}{" "}
                        {site.days_of_data === 1 ? "day" : "days"})
                      </span>
                    ) : (
                      <span>No data</span>
                    )}
                  </div>

                  <ArrowRight className="h-4 w-4 shrink-0 text-muted-foreground transition-transform group-hover:translate-x-0.5 group-hover:text-foreground" />
                </CardContent>
              </Card>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}