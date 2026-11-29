export interface ConfigResponse {
  advent_year: number;
  ticket_numbers: number[];
  base_tag_url: string;
  stop_url: string;
  max_pages: number;
}

export interface CalendarDaySummary {
  day: number;
  date: string;
  title: string | null;
  url: string | null;
  available: boolean;
  status: "available" | "unavailable";
}

export interface CalendarResponse {
  year: number;
  days: CalendarDaySummary[];
}

export type DayCheckStatus =
  | "unavailable"
  | "unchecked"
  | "no_win"
  | "won"
  | "text_match"
  | "error";

export interface WinRecord {
  date?: string;
  day?: number | null;
  url?: string;
  ticket_number?: number;
  sponsor?: string;
  prize?: string;
  [key: string]: unknown;
}

export interface DayCheckResult {
  day: number | null;
  date: string;
  title: string | null;
  url: string | null;
  status: Exclude<DayCheckStatus, "unchecked">;
  wins: WinRecord[];
  text_matches: Array<Record<string, unknown> | string | number>;
  text_fallback: boolean;
  needs_review: boolean;
  error: string | null;
}

export interface CheckAllResponse {
  year: number;
  days: DayCheckResult[];
  wins: WinRecord[];
  needs_review: DayCheckResult[];
}

export interface DoorState {
  day: number;
  date: string;
  title: string | null;
  url: string | null;
  available: boolean;
  status: DayCheckStatus;
  wins: WinRecord[];
  textMatches: Array<Record<string, unknown> | string | number>;
  needsReview: boolean;
  error: string | null;
  loading: boolean;
}
