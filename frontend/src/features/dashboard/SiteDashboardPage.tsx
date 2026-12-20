// Owned by Ali (F7). Route: /dashboard/sites/:siteId.
import { useParams } from "react-router";

import { SiteDashboard } from "./SiteDashboard";

export function SiteDashboardPage() {
  const { siteId } = useParams();
  return <SiteDashboard siteId={Number(siteId)} />;
}
