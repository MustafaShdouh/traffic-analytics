import { createContext } from "react";

import type { UserPublic } from "@/client";

export type AuthContextValue = {
  user: UserPublic | null;
  isAdmin: boolean;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<void>;
  logout: () => void;
};

export const AuthContext = createContext<AuthContextValue | null>(null);
