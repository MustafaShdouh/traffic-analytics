// All dates are shown in Amman time (contract section 6.5).
export const LOCAL_TZ = "Asia/Amman";

export function formatDateTime(iso: string): string {
  return new Intl.DateTimeFormat("en-GB", {
    timeZone: LOCAL_TZ, dateStyle: "medium", timeStyle: "short",
  }).format(new Date(iso));
}

export function formatDate(iso: string): string {
  return new Intl.DateTimeFormat("en-GB", { timeZone: LOCAL_TZ, dateStyle: "medium" }).format(
    new Date(iso),
  );
}

export const WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"] as const;
