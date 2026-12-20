// Owned by Ali (F7). Shared interface: contract section 6.5. Keep this signature:
// Adam embeds it on the admin site page for review before publishing.
// Shows KPI cards, counts over time, day-by-hour heatmap (7x24 grid, grey = No data),
// direction split with reachable share, and stops per hour (FR-25…FR-29).
import { Placeholder } from "@/components/Placeholder";

export function SiteDashboard({ siteId }: { siteId: number }) {
  return <Placeholder title={`Dashboard for site #${siteId}`} owner="Ali" feature="F7 (FR-25…FR-29)" />;
}
