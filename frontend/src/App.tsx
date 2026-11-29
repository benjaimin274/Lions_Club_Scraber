import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Loader2, RefreshCw, RotateCcw, Ticket, Trophy } from "lucide-react";
import {
  checkAllDays,
  checkDay,
  fetchCalendar,
  fetchConfig,
} from "./api/client";
import { BackgroundMusic } from "./components/BackgroundMusic";
import { DayDetailModal } from "./components/DayDetailModal";
import { FairyLights } from "./components/FairyLights";
import { SantaSleighFlyover } from "./components/SantaSleighFlyover";
import { Snowfall } from "./components/Snowfall";
import { WinterVillagePath } from "./components/WinterVillagePath";
import type {
  ConfigResponse,
  DayCheckResult,
  DoorState,
} from "./types/api";
import {
  clearSavedDoors,
  isCheckedDoorStatus,
  loadSavedDoors,
  saveDoors,
} from "./utils/doorStorage";
import { playDoorChime, playWinChord } from "./utils/sound";

function createInitialDoors(): DoorState[] {
  return Array.from({ length: 24 }, (_, idx) => {
    const day = idx + 1;
    return {
      day,
      date: `${String(day).padStart(2, "0")}.12.`,
      title: null,
      url: null,
      available: false,
      status: "unavailable",
      wins: [],
      textMatches: [],
      needsReview: false,
      error: null,
      loading: false,
    };
  });
}

function applyCheckResultToDoor(
  door: DoorState,
  result: DayCheckResult,
): DoorState {
  return {
    ...door,
    date: result.date || door.date,
    title: result.title ?? door.title,
    url: result.url ?? door.url,
    available: result.status !== "unavailable",
    status: result.status,
    wins: result.wins ?? [],
    textMatches: result.text_matches ?? [],
    needsReview: Boolean(result.needs_review),
    error: result.error ?? null,
    loading: false,
  };
}

export function App() {
  const [config, setConfig] = useState<ConfigResponse | null>(null);
  const [doors, setDoors] = useState<DoorState[]>(createInitialDoors);
  const [initialLoading, setInitialLoading] = useState(true);
  const [checkingAll, setCheckingAll] = useState(false);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [selectedDay, setSelectedDay] = useState<number | null>(null);

  const doorsRef = useRef<DoorState[]>(doors);
  doorsRef.current = doors;
  const configRef = useRef<ConfigResponse | null>(config);
  configRef.current = config;

  const loadInitialData = useCallback(async () => {
    setInitialLoading(true);
    setErrorMessage(null);
    try {
      const [cfg, calendar] = await Promise.all([fetchConfig(), fetchCalendar()]);
      setConfig(cfg);
      const savedByDay = loadSavedDoors(cfg.advent_year, cfg.ticket_numbers);
      setDoors((prev) => {
        const byDay = new Map(calendar.days.map((item) => [item.day, item]));
        return prev.map((door) => {
          const summary = byDay.get(door.day);
          if (!summary) return door;
          if (!summary.available) {
            return {
              ...door,
              date: summary.date,
              title: summary.title,
              url: summary.url,
              available: false,
              status: "unavailable",
              wins: [],
              textMatches: [],
              needsReview: false,
              error: null,
              loading: false,
            };
          }

          const saved = savedByDay.get(door.day);
          if (saved) {
            return {
              ...door,
              date: summary.date || saved.date,
              title: summary.title ?? saved.title,
              url: summary.url ?? saved.url,
              available: true,
              status: saved.status,
              wins: saved.wins,
              textMatches: saved.textMatches,
              needsReview: saved.needsReview,
              error: saved.error,
              loading: false,
            };
          }

          return {
            ...door,
            date: summary.date,
            title: summary.title,
            url: summary.url,
            available: true,
            status: "unchecked",
            wins: [],
            textMatches: [],
            needsReview: false,
            error: null,
            loading: false,
          };
        });
      });
    } catch (err) {
      const msg =
        err instanceof Error
          ? err.message
          : "Verbindung zum Backend fehlgeschlagen.";
      setErrorMessage(
        `${msg} – Bitte stelle sicher, dass das FastAPI-Backend unter Port 8000 läuft.`,
      );
    } finally {
      setInitialLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadInitialData();
  }, [loadInitialData]);

  const handleCheckDay = useCallback(
    async (day: number, forceRefresh = false) => {
      const existingDoor = doorsRef.current.find((d) => d.day === day);
      const alreadyChecked =
        existingDoor !== undefined && isCheckedDoorStatus(existingDoor.status);

      if (!forceRefresh) {
        playDoorChime();
      }

      setSelectedDay(day);

      if (!forceRefresh && alreadyChecked) {
        return;
      }

      setErrorMessage(null);
      setStatusMessage(null);
      setDoors((prev) =>
        prev.map((d) => (d.day === day ? { ...d, loading: true } : d)),
      );

      try {
        const result = await checkDay(day);
        setDoors((prev) => {
          const next = prev.map((d) =>
            d.day === day ? applyCheckResultToDoor(d, result) : d,
          );
          const activeConfig = configRef.current;
          if (activeConfig) {
            saveDoors(
              activeConfig.advent_year,
              activeConfig.ticket_numbers,
              next,
            );
          }
          return next;
        });

        if (result.status === "won") {
          playWinChord();
          setStatusMessage(
            `Türchen ${day}: ${result.wins.length} Treffer gefunden!`,
          );
        } else if (result.status === "text_match") {
          setStatusMessage(
            `Türchen ${day}: Möglicher Texttreffer – bitte prüfen.`,
          );
        } else if (result.status === "error") {
          setStatusMessage(
            `Türchen ${day}: Auswertung fehlgeschlagen (${result.error ?? "Unbekannter Fehler"}).`,
          );
        } else if (result.status === "no_win") {
          setStatusMessage(`Türchen ${day}: Leider kein Gewinn.`);
        }
      } catch (err) {
        setDoors((prev) =>
          prev.map((d) => (d.day === day ? { ...d, loading: false } : d)),
        );
        setErrorMessage(
          err instanceof Error
            ? err.message
            : `Fehler beim Prüfen von Türchen ${day}.`,
        );
      }
    },
    [],
  );

  const handleCheckAll = useCallback(async () => {
    setCheckingAll(true);
    setErrorMessage(null);
    setStatusMessage(null);

    try {
      const response = await checkAllDays();
      const byDay = new Map<number, DayCheckResult>();
      for (const item of response.days) {
        if (item.day !== null) {
          byDay.set(item.day, item);
        }
      }

      setDoors((prev) => {
        const next = prev.map((d) => {
          const res = byDay.get(d.day);
          return res ? applyCheckResultToDoor(d, res) : d;
        });
        const activeConfig = configRef.current;
        if (activeConfig) {
          saveDoors(
            activeConfig.advent_year,
            activeConfig.ticket_numbers,
            next,
          );
        }
        return next;
      });

      const totalWins = response.wins.length;
      if (totalWins > 0) {
        playWinChord();
      }
      setStatusMessage(
        totalWins > 0
          ? `Alle verfügbaren Türchen ausgewertet: ${totalWins} Gewinn(e) gefunden!`
          : `Alle ${response.days.length} verfügbaren Türchen ausgewertet – bisher keine Gewinne.`,
      );
    } catch (err) {
      setErrorMessage(
        err instanceof Error
          ? err.message
          : "Auswertung der verfügbaren Türchen fehlgeschlagen.",
      );
    } finally {
      setCheckingAll(false);
    }
  }, []);

  const handleResetSavedDoors = useCallback(() => {
    const activeConfig = configRef.current;
    if (activeConfig) {
      clearSavedDoors(activeConfig.advent_year, activeConfig.ticket_numbers);
    }
    setDoors((prev) =>
      prev.map((door) => ({
        ...door,
        status: door.available ? "unchecked" : "unavailable",
        wins: [],
        textMatches: [],
        needsReview: false,
        error: null,
        loading: false,
      })),
    );
    setErrorMessage(null);
    setStatusMessage("Gespeicherter Türchen-Stand zurückgesetzt.");
  }, []);

  const { totalWins, availableCount, checkedCount } = useMemo(() => {
    let wins = 0;
    let available = 0;
    let checked = 0;

    for (const door of doors) {
      if (door.available) available += 1;
      if (isCheckedDoorStatus(door.status)) {
        checked += 1;
      }
      wins += door.wins.length;
    }

    return {
      totalWins: wins,
      availableCount: available,
      checkedCount: checked,
    };
  }, [doors]);

  const selectedDoor = useMemo(
    () =>
      selectedDay !== null
        ? (doors.find((d) => d.day === selectedDay) ?? null)
        : null,
    [doors, selectedDay],
  );

  return (
    <div className="relative min-h-screen pb-12 text-amber-50">
      <BackgroundMusic />
      <Snowfall />
      <SantaSleighFlyover />
      <FairyLights />

      <main className="relative z-10 mx-auto flex w-full max-w-3xl flex-col gap-5 px-3 pt-2 sm:px-6">
        {/* Compact Festive Header */}
        <header className="rounded-3xl border border-amber-400/25 bg-gradient-to-br from-emerald-950/90 via-[#0a2622]/95 to-rose-950/60 p-4 shadow-2xl shadow-black/50 backdrop-blur-md sm:p-6">
          <h1 className="font-festive text-2xl font-bold leading-tight text-amber-50 sm:text-3xl">
            Lions Club Horb-Sulz Adventskalender
          </h1>

          {/* Configured Losnummern */}
          <div className="mt-3 flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1.5 text-xs font-medium text-emerald-200/85">
              <Ticket className="h-3.5 w-3.5 text-amber-300" />
              Losnummern:
            </span>
            {config?.ticket_numbers?.length ? (
              config.ticket_numbers.map((num) => (
                <span
                  key={num}
                  className="rounded-lg border border-amber-300/30 bg-emerald-900/70 px-2.5 py-0.5 text-xs font-semibold tracking-wide text-amber-100"
                >
                  {num}
                </span>
              ))
            ) : (
              <span className="text-xs text-slate-400">
                {initialLoading ? "Lade…" : "Keine Losnummern konfiguriert"}
              </span>
            )}
          </div>

          {/* Total Wins Banner */}
          <div
            className={`mt-4 flex flex-wrap items-center justify-between gap-2 rounded-2xl border px-4 py-3 ${
              totalWins > 0
                ? "border-amber-300/70 bg-gradient-to-r from-amber-500/25 via-amber-600/20 to-rose-800/25"
                : "border-emerald-700/50 bg-emerald-950/60"
            }`}
          >
            <div className="flex items-center gap-2.5">
              <Trophy
                className={`h-5 w-5 ${
                  totalWins > 0 ? "text-amber-300" : "text-emerald-300/70"
                }`}
              />
              <div>
                <p className="text-sm font-bold text-amber-50">
                  {totalWins > 0
                    ? `${totalWins} Gewinn${totalWins === 1 ? "" : "e"} insgesamt!`
                    : "Noch keine Gewinne gefunden"}
                </p>
                <p className="text-xs text-emerald-200/75">
                  {checkedCount} von {availableCount} verfügbaren Türchen geprüft
                </p>
              </div>
            </div>
          </div>

          {/* Action Button */}
          <div className="mt-4">
            <button
              type="button"
              disabled={checkingAll || initialLoading}
              onClick={() => void handleCheckAll()}
              className="flex min-h-[46px] w-full cursor-pointer items-center justify-center gap-2 rounded-xl border border-rose-400/45 bg-gradient-to-r from-rose-800 to-rose-700 px-4 py-2.5 text-sm font-bold text-amber-50 shadow-lg shadow-rose-950/40 transition hover:brightness-110 active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-60"
            >
              {checkingAll ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <RefreshCw className="h-4 w-4" />
              )}
              Alle verfügbaren Türchen prüfen
            </button>
            <div className="mt-2 flex justify-end">
              <button
                type="button"
                disabled={checkingAll || initialLoading}
                onClick={handleResetSavedDoors}
                className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg px-2 py-1 text-xs text-emerald-200/75 transition hover:bg-emerald-900/40 hover:text-amber-100 disabled:cursor-not-allowed disabled:opacity-50"
              >
                <RotateCcw className="h-3.5 w-3.5" />
                Gespeicherte Türchen zurücksetzen
              </button>
            </div>
          </div>

          {/* Feedback / Error Banners */}
          {statusMessage && (
            <p className="mt-3 rounded-xl border border-amber-300/30 bg-emerald-900/60 px-3 py-2 text-xs font-medium text-amber-100">
              {statusMessage}
            </p>
          )}
          {errorMessage && (
            <div className="mt-3 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-rose-400/50 bg-rose-950/80 px-3 py-2 text-xs text-rose-100">
              <span>{errorMessage}</span>
              <button
                type="button"
                onClick={() => void loadInitialData()}
                className="cursor-pointer rounded-lg border border-rose-300/40 bg-rose-800/60 px-2.5 py-1 font-semibold hover:bg-rose-700/70"
              >
                Erneut versuchen
              </button>
            </div>
          )}
        </header>

        {/* Winter Village 24-Door Path */}
        <WinterVillagePath doors={doors} onCheckDay={handleCheckDay} />

        <footer className="pb-2 text-center text-[11px] text-emerald-200/55">
          Hintergrundmusik: „Jingle Bells“ – Kevin MacLeod (incompetech.com, CC BY 3.0)
        </footer>
      </main>

      <DayDetailModal
        door={selectedDoor}
        onClose={() => setSelectedDay(null)}
        onRefresh={(day) => void handleCheckDay(day, true)}
      />
    </div>
  );
}

export default App;
