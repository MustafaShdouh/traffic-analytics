// Configures the generated API client. Owned by Mustafa.
// Import API functions from "@/client" (generated), e.g. `import { authReadMe } from "@/client"`.
import { client } from "@/client/client.gen";

export const TOKEN_KEY = "access_token";
export const API_URL: string = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

client.setConfig({
  baseUrl: API_URL,
  // Sent as "Authorization: Bearer <token>" on every endpoint that needs a login.
  auth: () => localStorage.getItem(TOKEN_KEY) ?? undefined,
});

// Any 401 means the token is missing or expired: drop it and go to the login page.
client.interceptors.response.use((response) => {
  if (response.status === 401 && localStorage.getItem(TOKEN_KEY)) {
    localStorage.removeItem(TOKEN_KEY);
    if (window.location.pathname !== "/login") window.location.assign("/login");
  }
  return response;
});

/** Turn an API error body ({"detail": ...}) into a readable message. */
export function errorMessage(error: unknown, fallback = "Something went wrong"): string {
  if (error && typeof error === "object" && "detail" in error) {
    const detail = (error as { detail: unknown }).detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail) && detail[0]?.msg) return String(detail[0].msg);
  }
  return fallback;
}

export { client };
