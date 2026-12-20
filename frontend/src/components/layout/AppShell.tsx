// Header + sidebar, links depend on the role. Owned by Mustafa.
import { BarChart3, Building2, LogOut, Video } from "lucide-react";
import { NavLink, Outlet } from "react-router";

import { useAuth } from "@/auth/useAuth";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

const adminLinks = [
  { to: "/admin/clients", label: "Clients & sites", icon: Building2 },
  { to: "/dashboard", label: "Dashboards", icon: BarChart3 },
  { to: "/admin/live", label: "Live preview", icon: Video },
];
const clientLinks = [{ to: "/dashboard", label: "My sites", icon: BarChart3 }];

export function AppShell() {
  const { user, isAdmin, logout } = useAuth();
  const links = isAdmin ? adminLinks : clientLinks;
  return (
    <div className="flex min-h-screen">
      <aside className="hidden w-60 shrink-0 flex-col border-r bg-muted/40 p-4 md:flex">
        <div className="mb-6 px-2 text-lg font-semibold">Traffic Analytics</div>
        <nav className="flex flex-col gap-1">
          {links.map(({ to, label, icon: Icon }) => (
            <NavLink key={to} to={to}
              className={({ isActive }) => cn(
                "flex items-center gap-2 rounded-md px-2 py-2 text-sm hover:bg-accent",
                isActive && "bg-accent font-medium",
              )}>
              <Icon className="size-4" /> {label}
            </NavLink>
          ))}
        </nav>
      </aside>
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-14 items-center justify-end gap-3 border-b px-6">
          <span className="text-sm text-muted-foreground">
            {user?.full_name ?? user?.email} · {user?.role}
          </span>
          <Button variant="ghost" size="sm" onClick={logout}><LogOut /> Log out</Button>
        </header>
        <main className="flex-1 p-6"><Outlet /></main>
      </div>
    </div>
  );
}
