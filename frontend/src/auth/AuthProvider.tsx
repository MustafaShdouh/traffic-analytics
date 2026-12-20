// Login state for the whole app. Owned by Zaid (F1). Contract section 6.5.
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { type ReactNode, useCallback, useMemo } from "react";

import { authLoginAccessToken, authReadMe } from "@/client";
import { errorMessage, TOKEN_KEY } from "@/lib/api";

import { AuthContext, type AuthContextValue } from "./context";

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const hasToken = Boolean(localStorage.getItem(TOKEN_KEY));

  const me = useQuery({
    queryKey: ["me"],
    queryFn: async () => (await authReadMe({ throwOnError: true })).data,
    enabled: hasToken,
    staleTime: Infinity,
  });

  const login = useCallback(
    async (email: string, password: string) => {
      const { data, error } = await authLoginAccessToken({ body: { username: email, password } });
      if (error || !data) throw new Error(errorMessage(error, "Login failed"));
      localStorage.setItem(TOKEN_KEY, data.access_token);
      await queryClient.resetQueries({ queryKey: ["me"] });
      await queryClient.fetchQuery({
        queryKey: ["me"],
        queryFn: async () => (await authReadMe({ throwOnError: true })).data,
      });
    },
    [queryClient],
  );

  const logout = useCallback(() => {
    localStorage.removeItem(TOKEN_KEY);
    queryClient.clear();
    window.location.assign("/login");
  }, [queryClient]);

  const value = useMemo<AuthContextValue>(() => {
    const user = hasToken ? (me.data ?? null) : null;
    return {
      user,
      isAdmin: user?.role === "admin",
      isLoading: hasToken && me.isPending,
      login,
      logout,
    };
  }, [hasToken, me.data, me.isPending, login, logout]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
