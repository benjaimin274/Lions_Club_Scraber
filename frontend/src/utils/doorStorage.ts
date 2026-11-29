import type { DayCheckStatus, DoorState, WinRecord } from "../types/api";

const STORAGE_PREFIX = "lions-adventskalender:v1";
const STORAGE_VERSION = 1;

export type PersistedDoorStatus = "won" | "no_win" | "text_match" | "error";

export interface PersistedDoorEntry {
  day: number;
  status: PersistedDoorStatus;
  wins: WinRecord[];
  textMatches: Array<Record<string, unknown> | string | number>;
  needsReview: boolean;
  error: string | null;
  title: string | null;
  url: string | null;
  date: string;
}

interface PersistedDoorPayload {
  version: number;
  doors: PersistedDoorEntry[];
}

function isPlainObject(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isValidTextMatch(
  value: unknown,
): value is Record<string, unknown> | string | number {
  return (
    typeof value === "string" ||
    (typeof value === "number" && Number.isFinite(value)) ||
    isPlainObject(value)
  );
}

/**
 * Return true if the given door status represents an evaluated/checked state
 * suitable for persistence.
 */
export function isCheckedDoorStatus(
  status: DayCheckStatus,
): status is PersistedDoorStatus {
  return (
    status === "won" ||
    status === "no_win" ||
    status === "text_match" ||
    status === "error"
  );
}

/**
 * Build a deterministic, versioned localStorage key scoped to the configured
 * Advent year and sorted ticket numbers.
 */
export function buildDoorStorageKey(
  adventYear: number,
  ticketNumbers: number[],
): string {
  const sortedTickets = [...ticketNumbers]
    .filter((num) => Number.isFinite(num))
    .sort((a, b) => a - b);
  const ticketSegment =
    sortedTickets.length > 0 ? sortedTickets.join(",") : "none";
  return `${STORAGE_PREFIX}:${adventYear}:${ticketSegment}`;
}

function parsePersistedEntry(raw: unknown): PersistedDoorEntry | null {
  if (!isPlainObject(raw)) return null;

  const { day, status, wins, textMatches, needsReview, error, title, url, date } =
    raw;

  if (
    typeof day !== "number" ||
    !Number.isInteger(day) ||
    day < 1 ||
    day > 24
  ) {
    return null;
  }

  if (
    typeof status !== "string" ||
    !isCheckedDoorStatus(status as DayCheckStatus)
  ) {
    return null;
  }

  if (!Array.isArray(wins) || !wins.every(isPlainObject)) {
    return null;
  }

  if (!Array.isArray(textMatches) || !textMatches.every(isValidTextMatch)) {
    return null;
  }

  if (typeof needsReview !== "boolean") {
    return null;
  }

  if (error !== null && typeof error !== "string") {
    return null;
  }

  if (title !== null && typeof title !== "string") {
    return null;
  }

  if (url !== null && typeof url !== "string") {
    return null;
  }

  if (typeof date !== "string") {
    return null;
  }

  return {
    day,
    status: status as PersistedDoorStatus,
    wins: wins as WinRecord[],
    textMatches: textMatches as Array<
      Record<string, unknown> | string | number
    >,
    needsReview,
    error,
    title,
    url,
    date,
  };
}

/**
 * Load and validate previously persisted door states from localStorage.
 * Returns an empty map if storage is unavailable or data is malformed.
 */
export function loadSavedDoors(
  adventYear: number,
  ticketNumbers: number[],
): Map<number, PersistedDoorEntry> {
  const result = new Map<number, PersistedDoorEntry>();

  try {
    if (typeof window === "undefined" || !window.localStorage) {
      return result;
    }

    const key = buildDoorStorageKey(adventYear, ticketNumbers);
    const raw = window.localStorage.getItem(key);
    if (!raw) {
      return result;
    }

    const parsed: unknown = JSON.parse(raw);
    if (!isPlainObject(parsed) || parsed.version !== STORAGE_VERSION) {
      return result;
    }

    if (!Array.isArray(parsed.doors)) {
      return result;
    }

    for (const item of parsed.doors) {
      const entry = parsePersistedEntry(item);
      if (entry) {
        result.set(entry.day, entry);
      }
    }
  } catch {
    return new Map();
  }

  return result;
}

/**
 * Persist all evaluated doors (excluding transient loading or unchecked states)
 * to localStorage under the active config key.
 */
export function saveDoors(
  adventYear: number,
  ticketNumbers: number[],
  doors: DoorState[],
): void {
  try {
    if (typeof window === "undefined" || !window.localStorage) {
      return;
    }

    const entries: PersistedDoorEntry[] = [];
    for (const door of doors) {
      if (
        !Number.isInteger(door.day) ||
        door.day < 1 ||
        door.day > 24 ||
        !isCheckedDoorStatus(door.status)
      ) {
        continue;
      }

      entries.push({
        day: door.day,
        status: door.status,
        wins: door.wins,
        textMatches: door.textMatches,
        needsReview: door.needsReview,
        error: door.error,
        title: door.title,
        url: door.url,
        date: door.date,
      });
    }

    const payload: PersistedDoorPayload = {
      version: STORAGE_VERSION,
      doors: entries,
    };
    const key = buildDoorStorageKey(adventYear, ticketNumbers);
    window.localStorage.setItem(key, JSON.stringify(payload));
  } catch {
    // Ignore storage unavailability or quota errors so app remains functional.
  }
}

/**
 * Remove persisted door state for the given Advent year and ticket numbers.
 */
export function clearSavedDoors(
  adventYear: number,
  ticketNumbers: number[],
): void {
  try {
    if (typeof window === "undefined" || !window.localStorage) {
      return;
    }

    const key = buildDoorStorageKey(adventYear, ticketNumbers);
    window.localStorage.removeItem(key);
  } catch {
    // Ignore storage unavailability errors.
  }
}
