import type {
  CalendarResponse,
  CheckAllResponse,
  ConfigResponse,
  DayCheckResult,
} from "../types/api";
import {
  DEMO_CALENDAR,
  DEMO_CONFIG,
  getDemoAllResults,
  getDemoDayResult,
  isDemoMode,
} from "./demoData";

async function fetchJson<T>(url: string): Promise<T> {
  const response = await fetch(url, {
    headers: { Accept: "application/json" },
  });
  if (!response.ok) {
    throw new Error(`API-Fehler (${response.status} ${response.statusText})`);
  }
  return (await response.json()) as T;
}

export async function fetchConfig(): Promise<ConfigResponse> {
  if (isDemoMode()) return DEMO_CONFIG;
  return fetchJson<ConfigResponse>("/api/config");
}

export async function fetchCalendar(): Promise<CalendarResponse> {
  if (isDemoMode()) return DEMO_CALENDAR;
  return fetchJson<CalendarResponse>("/api/calendar");
}

export async function checkToday(): Promise<DayCheckResult> {
  if (isDemoMode()) return getDemoDayResult(1);
  return fetchJson<DayCheckResult>("/api/check/today");
}

export async function checkDay(day: number): Promise<DayCheckResult> {
  if (isDemoMode()) return getDemoDayResult(day);
  return fetchJson<DayCheckResult>(`/api/check/day/${day}`);
}

export async function checkAllDays(): Promise<CheckAllResponse> {
  if (isDemoMode()) return getDemoAllResults();
  return fetchJson<CheckAllResponse>("/api/check/all");
}
