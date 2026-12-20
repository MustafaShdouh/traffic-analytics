// Owned by Adam (F3, F6). Route: /admin/sites/:siteId.
// Site settings, videos + upload, jobs with progress, publish/unpublish, and an embedded
// <SiteDashboard siteId={...} /> (from Ali) so the admin can review before publishing.
import { useParams } from "react-router";

import { Placeholder } from "@/components/Placeholder";

export function SitePage() {
  const { siteId } = useParams();
  return <Placeholder title={`Site #${siteId}`} owner="Adam" feature="F3, F6 (FR-6…FR-9, FR-15, FR-20…FR-23)" />;
}
