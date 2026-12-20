// Owned by Adam (F2). Route: /admin/clients/:clientId. Client details, its users and sites.
import { useParams } from "react-router";

import { Placeholder } from "@/components/Placeholder";

export function ClientDetailPage() {
  const { clientId } = useParams();
  return <Placeholder title={`Client #${clientId}`} owner="Adam" feature="F2 (FR-3, FR-4, FR-5)" />;
}
