// Route guard. Owned by Zaid (F1). Contract section 6.5.
// The backend enforces access too (NFR-2); this only keeps people off pages they can't use.
import type { ReactNode } from "react";
import { Navigate } from "react-router";

import { useAuth } from "./useAuth";

type Props = { role?: "admin" | "client" | "any"; children: ReactNode };

export function RequireRole({ role = "any", children }: Props) {
  const { user, isLoading } = useAuth();
  if (isLoading) return <div className="p-8 text-muted-foreground">Loading…</div>;
  if (!user) return <Navigate to="/login" replace />;
  if (role === "admin" && user.role !== "admin") return <Navigate to="/" replace />;
  if (role === "client" && user.role !== "client") return <Navigate to="/" replace />;
  return <>{children}</>;
}

/** "/" sends admins to the admin area and clients to their dashboard. */
export function HomeRedirect() {
  const { user, isLoading } = useAuth();
  if (isLoading) return <div className="p-8 text-muted-foreground">Loading…</div>;
  if (!user) return <Navigate to="/login" replace />;
  return <Navigate to={user.role === "admin" ? "/admin/clients" : "/dashboard"} replace />;
}
