import type {
  CalendarResponse,
  CheckAllResponse,
  ConfigResponse,
  DayCheckResult,
} from "../types/api";

export function isDemoMode(): boolean {
  if (typeof window === "undefined") {
    return false;
  }
  return new URLSearchParams(window.location.search).get("demo") === "1";
}

export const DEMO_CONFIG: ConfigResponse = {
  advent_year: 2026,
  ticket_numbers: [1234, 5678, 9012],
  base_tag_url: "https://lionshorbsulz.de/tag/adventskalender/",
  stop_url: "https://lionshorbsulz.de/2026/12/01/die-ersten-gewinnzahlen-2026/",
  max_pages: 10,
};

const DEMO_AVAILABLE_DAYS = 3;

export const DEMO_CALENDAR: CalendarResponse = {
  year: 2026,
  days: Array.from({ length: 24 }, (_, idx) => {
    const day = idx + 1;
    const available = day <= DEMO_AVAILABLE_DAYS;
    const date = `${String(day).padStart(2, "0")}.12.2026`;
    return {
      day,
      date,
      title: available ? `Gewinnzahlen vom ${date}` : null,
      url: available
        ? `https://lionshorbsulz.de/2026/12/${String(day).padStart(2, "0")}/gewinnzahlen-${day}/`
        : null,
      available,
      status: available ? "available" : "unavailable",
    };
  }),
};

const DEMO_DAY_RESULTS: Record<number, DayCheckResult> = {
  1: {
    day: 1,
    date: "01.12.2026",
    title: "Die ersten Gewinnzahlen 2026",
    url: "https://lionshorbsulz.de/2026/12/01/gewinnzahlen-1/",
    status: "won",
    wins: [
      {
        date: "01.12.2026",
        sponsor: "Bäckerei Mustermann",
        prize: "Frühstücksgutschein über 30 €",
        ticket_number: 1234,
        url: "https://lionshorbsulz.de/2026/12/01/gewinnzahlen-1/",
      },
    ],
    text_matches: [],
    text_fallback: false,
    needs_review: false,
    error: null,
  },
};

export function getDemoDayResult(day: number): DayCheckResult {
  if (day > DEMO_AVAILABLE_DAYS || day < 1) {
    return {
      day,
      date: `${String(day).padStart(2, "0")}.12.2026`,
      title: null,
      url: null,
      status: "unavailable",
      wins: [],
      text_matches: [],
      text_fallback: false,
      needs_review: false,
      error: null,
    };
  }
  const preset = DEMO_DAY_RESULTS[day];
  if (preset) {
    return preset;
  }
  const date = `${String(day).padStart(2, "0")}.12.2026`;
  return {
    day,
    date,
    title: `Gewinnzahlen vom ${date}`,
    url: `https://lionshorbsulz.de/2026/12/${String(day).padStart(2, "0")}/gewinnzahlen-${day}/`,
    status: "no_win",
    wins: [],
    text_matches: [],
    text_fallback: false,
    needs_review: false,
    error: null,
  };
}

export function getDemoAllResults(): CheckAllResponse {
  const days = Array.from({ length: DEMO_AVAILABLE_DAYS }, (_, idx) =>
    getDemoDayResult(idx + 1),
  );
  return {
    year: 2026,
    days,
    wins: days.flatMap((d) => d.wins),
    needs_review: days.filter((d) => d.needs_review),
  };
}
