// Every route is registered here already (contract section 6.6). Owned by Mustafa.
// Build your pages inside your own feature folder; you should not need to edit this file.
import { createBrowserRouter, Navigate } from "react-router";

import { LoginPage } from "@/auth/LoginPage";
import { HomeRedirect, RequireRole } from "@/auth/RequireRole";
import { AppShell } from "@/components/layout/AppShell";
import { CalibratePage } from "@/features/admin/CalibratePage";
import { ClientDetailPage } from "@/features/admin/ClientDetailPage";
import { ClientsPage } from "@/features/admin/ClientsPage";
import { SitePage } from "@/features/admin/SitePage";
import { DashboardHomePage } from "@/features/dashboard/DashboardHomePage";
import { SiteDashboardPage } from "@/features/dashboard/SiteDashboardPage";
import { LivePreviewPage } from "@/features/preview/LivePreviewPage";

export const router = createBrowserRouter([
  { path: "/login", element: <LoginPage /> },
  { path: "/", element: <HomeRedirect /> },
  {
    element: (
      <RequireRole role="admin">
        <AppShell />
      </RequireRole>
    ),
    children: [
      { path: "/admin", element: <Navigate to="/admin/clients" replace /> },
      { path: "/admin/clients", element: <ClientsPage /> },
      { path: "/admin/clients/:clientId", element: <ClientDetailPage /> },
      { path: "/admin/sites/:siteId", element: <SitePage /> },
      { path: "/admin/videos/:videoId/calibrate", element: <CalibratePage /> },
      { path: "/admin/live", element: <LivePreviewPage /> },
    ],
  },
  {
    // Clients and admins (admins can review any site)
    element: (
      <RequireRole role="any">
        <AppShell />
      </RequireRole>
    ),
    children: [
      { path: "/dashboard", element: <DashboardHomePage /> },
      { path: "/dashboard/sites/:siteId", element: <SiteDashboardPage /> },
    ],
  },
  { path: "*", element: <Navigate to="/" replace /> },
]);
