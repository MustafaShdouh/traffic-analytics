// Owned by Ali (F7). Route: /dashboard/sites/:siteId.
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft } from "lucide-react";
import { Link, useParams } from "react-router";

import { dashboardListSites } from "@/client";

import { SiteDashboard } from "./SiteDashboard";

export function SiteDashboardPage() {
  const { siteId } = useParams();
  const numericSiteId = Number(siteId);
  const validId = Number.isFinite(numericSiteId) && numericSiteId > 0;

  const sitesQuery = useQuery({
    queryKey: ["dashboard", "sites"],
    enabled: validId,
    queryFn: async () => {
      const { data } = await dashboardListSites({ throwOnError: true });
      return data;
    },
  });

  const site = sitesQuery.data?.find((s) => s.id === numericSiteId);
  const title = site?.name ?? (sitesQuery.isPending && validId ? "Loading…" : "Site dashboard");

  return (
    <div className="space-y-6">
      <div className="space-y-1">
        <Link
          to="/dashboard"
          className="inline-flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to sites
        </Link>
        <h1 className="text-2xl font-semibold tracking-tight">{title}</h1>
      </div>
      <SiteDashboard siteId={numericSiteId} />
    </div>
  );
}