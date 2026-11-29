import { useEffect } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  ExternalLink,
  Loader2,
  RefreshCw,
  SearchCheck,
  Sparkles,
  Trophy,
  X,
} from "lucide-react";
import type { DoorState, WinRecord } from "../types/api";

interface DayDetailModalProps {
  door: DoorState | null;
  onClose: () => void;
  onRefresh: (day: number) => void;
}

function renderWinValue(value: unknown): string {
  if (value === null || value === undefined || value === "") {
    return "–";
  }
  return String(value);
}

function formatTextMatch(
  match: Record<string, unknown> | string | number,
): { ticket: string | null; excerpt: string } {
  if (typeof match === "object" && match !== null) {
    const ticket =
      match.ticket_number !== undefined && match.ticket_number !== null
        ? String(match.ticket_number)
        : null;
    const excerpt =
      typeof match.excerpt === "string" && match.excerpt.trim().length > 0
        ? match.excerpt
        : JSON.stringify(match);
    return { ticket, excerpt };
  }
  return { ticket: null, excerpt: String(match) };
}

/**
 * Mobile-friendly German modal showing the check result for a single Advent door.
 */
export function DayDetailModal({
  door,
  onClose,
  onRefresh,
}: DayDetailModalProps) {
  useEffect(() => {
    if (!door) return;
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        onClose();
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [door, onClose]);

  if (!door) return null;

  const isChecked =
    door.status === "won" ||
    door.status === "no_win" ||
    door.status === "text_match" ||
    door.status === "error";

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="day-modal-title"
      onClick={(event) => {
        if (event.target === event.currentTarget) {
          onClose();
        }
      }}
      className="fixed inset-0 z-50 flex items-end justify-center bg-black/75 p-0 backdrop-blur-sm sm:items-center sm:p-4"
    >
      <div className="relative flex max-h-[90vh] w-full max-w-xl flex-col overflow-hidden rounded-t-3xl border border-amber-300/35 bg-gradient-to-b from-[#0c2d27] via-[#08211d] to-[#051517] text-amber-50 shadow-2xl shadow-black/70 sm:rounded-3xl">
        {/* Modal Header */}
        <div className="flex items-start justify-between gap-3 border-b border-emerald-800/60 px-5 py-4 sm:px-6">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h2
                id="day-modal-title"
                className="font-festive text-2xl font-bold text-amber-100"
              >
                Türchen {door.day}
              </h2>
              <span className="rounded-full border border-amber-300/35 bg-amber-400/15 px-2.5 py-0.5 text-xs font-semibold text-amber-200">
                {door.date}
              </span>
            </div>
            {door.title && (
              <p className="mt-1 text-xs text-emerald-200/80">{door.title}</p>
            )}
          </div>

          <div className="flex items-center gap-1.5">
            {isChecked && (
              <button
                type="button"
                disabled={door.loading}
                onClick={() => onRefresh(door.day)}
                aria-label="Erneut prüfen"
                title="Erneut prüfen"
                className="inline-flex h-9 cursor-pointer items-center gap-1.5 rounded-xl border border-emerald-700/60 bg-emerald-950/70 px-2.5 text-xs font-medium text-emerald-200 transition hover:border-amber-300/50 hover:text-amber-100 disabled:cursor-not-allowed disabled:opacity-50"
              >
                <RefreshCw
                  className={`h-3.5 w-3.5 ${door.loading ? "animate-spin" : ""}`}
                />
                <span className="hidden sm:inline">Erneut prüfen</span>
              </button>
            )}
            <button
              type="button"
              onClick={onClose}
              aria-label="Schließen"
              className="inline-flex h-9 w-9 cursor-pointer items-center justify-center rounded-xl border border-emerald-700/60 bg-emerald-950/70 text-emerald-200 transition hover:border-amber-300/50 hover:text-amber-50 focus:outline-none focus-visible:ring-2 focus-visible:ring-amber-300"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>

        {/* Modal Body */}
        <div className="overflow-y-auto px-5 py-5 sm:px-6">
          {door.loading ? (
            <div className="flex flex-col items-center justify-center gap-3 py-8 text-center">
              <Loader2 className="h-8 w-8 animate-spin text-amber-300" />
              <p className="text-sm font-medium text-amber-100">
                Gewinnzahlen für Türchen {door.day} werden geladen…
              </p>
            </div>
          ) : door.status === "won" ? (
            <div className="space-y-4">
              <div className="flex items-center gap-3 rounded-2xl border border-amber-300/60 bg-gradient-to-r from-amber-500/25 via-amber-600/20 to-rose-800/25 p-4">
                <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-amber-400/20 text-amber-300">
                  <Trophy className="h-5 w-5" />
                </div>
                <div>
                  <p className="font-festive flex items-center gap-1.5 text-lg font-bold text-amber-100">
                    Herzlichen Glückwunsch!
                    <Sparkles className="h-4 w-4 text-amber-300" />
                  </p>
                  <p className="text-xs text-amber-200/90">
                    {door.wins.length} Gewinn
                    {door.wins.length === 1 ? "" : "e"} bei Türchen {door.day}{" "}
                    gefunden.
                  </p>
                </div>
              </div>

              {/* Desktop table */}
              <div className="hidden overflow-hidden rounded-2xl border border-amber-300/30 bg-emerald-950/50 sm:block">
                <table className="w-full text-left text-sm">
                  <thead className="border-b border-amber-300/20 bg-emerald-900/50 text-xs uppercase tracking-wider text-amber-200/90">
                    <tr>
                      <th className="px-4 py-2.5 font-semibold">Sponsor</th>
                      <th className="px-4 py-2.5 font-semibold">Gewinn</th>
                      <th className="px-4 py-2.5 text-right font-semibold">
                        Gewinnzahl
                      </th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-emerald-800/50">
                    {door.wins.map((win: WinRecord, idx: number) => (
                      <tr key={`${win.ticket_number ?? idx}-${idx}`}>
                        <td className="px-4 py-3 font-medium text-amber-50">
                          {renderWinValue(win.sponsor)}
                        </td>
                        <td className="px-4 py-3 text-emerald-100/90">
                          {renderWinValue(win.prize)}
                        </td>
                        <td className="px-4 py-3 text-right">
                          <span className="inline-block rounded-lg border border-amber-300/40 bg-amber-400/20 px-2.5 py-0.5 text-xs font-bold text-amber-200">
                            {renderWinValue(win.ticket_number)}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {/* Mobile cards */}
              <div className="space-y-2.5 sm:hidden">
                {door.wins.map((win: WinRecord, idx: number) => (
                  <div
                    key={`${win.ticket_number ?? idx}-${idx}`}
                    className="rounded-2xl border border-amber-300/30 bg-emerald-950/60 p-3.5"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-semibold uppercase tracking-wider text-emerald-300/80">
                        Sponsor
                      </span>
                      <span className="rounded-lg border border-amber-300/40 bg-amber-400/20 px-2 py-0.5 text-xs font-bold text-amber-200">
                        Gewinnzahl: {renderWinValue(win.ticket_number)}
                      </span>
                    </div>
                    <p className="mt-1 text-sm font-semibold text-amber-50">
                      {renderWinValue(win.sponsor)}
                    </p>
                    <p className="mt-2 text-xs font-semibold uppercase tracking-wider text-emerald-300/80">
                      Gewinn
                    </p>
                    <p className="mt-0.5 text-sm text-emerald-100/90">
                      {renderWinValue(win.prize)}
                    </p>
                  </div>
                ))}
              </div>
            </div>
          ) : door.status === "no_win" ? (
            <div className="flex items-start gap-3 rounded-2xl border border-emerald-700/50 bg-emerald-950/60 p-4">
              <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-emerald-400" />
              <div>
                <p className="text-sm font-semibold text-amber-50">
                  Leider kein Treffer bei deinen Losnummern.
                </p>
                <p className="mt-1 text-xs text-emerald-200/75">
                  Vielleicht bringt dir das nächste Türchen mehr Glück!
                </p>
              </div>
            </div>
          ) : door.status === "text_match" ? (
            <div className="space-y-3">
              <div className="flex items-start gap-3 rounded-2xl border border-amber-400/50 bg-amber-950/40 p-4">
                <SearchCheck className="mt-0.5 h-5 w-5 shrink-0 text-amber-300" />
                <div>
                  <p className="text-sm font-semibold text-amber-100">
                    Möglicher Texttreffer gefunden
                  </p>
                  <p className="mt-1 text-xs text-amber-200/80">
                    Die Tabelle konnte nicht eindeutig geparst werden, aber eine
                    Losnummer wurde im Text gefunden. Bitte direkt im Beitrag
                    prüfen.
                  </p>
                </div>
              </div>

              {door.textMatches.length > 0 && (
                <div className="space-y-2">
                  {door.textMatches.map((item, idx) => {
                    const { ticket, excerpt } = formatTextMatch(item);
                    return (
                      <div
                        key={idx}
                        className="rounded-xl border border-amber-300/25 bg-emerald-950/60 p-3 text-xs"
                      >
                        {ticket && (
                          <span className="mb-1.5 inline-block rounded-md border border-amber-300/40 bg-amber-400/20 px-2 py-0.5 font-bold text-amber-200">
                            Losnummer {ticket}
                          </span>
                        )}
                        <p className="leading-relaxed text-emerald-100/90">
                          {excerpt}
                        </p>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          ) : door.status === "error" ? (
            <div className="flex items-start gap-3 rounded-2xl border border-rose-500/50 bg-rose-950/50 p-4">
              <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-rose-400" />
              <div>
                <p className="text-sm font-semibold text-rose-100">
                  Beim Auswerten dieses Türchens ist ein Fehler aufgetreten.
                </p>
                {door.error && (
                  <p className="mt-1 text-xs text-rose-200/85">
                    Fehlerdetails: {door.error}
                  </p>
                )}
              </div>
            </div>
          ) : null}

          {door.url && (
            <div className="mt-5">
              <a
                href={door.url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex w-full items-center justify-center gap-2 rounded-xl border border-amber-300/35 bg-emerald-900/50 px-4 py-2.5 text-xs font-semibold text-amber-200 transition hover:border-amber-300/70 hover:bg-emerald-900/80 hover:text-amber-100"
              >
                <ExternalLink className="h-3.5 w-3.5" />
                Zum Beitrag auf lionshorbsulz.de
              </a>
            </div>
          )}
        </div>

        {/* Modal Footer */}
        <div className="border-t border-emerald-800/60 px-5 py-3.5 sm:px-6">
          <button
            type="button"
            onClick={onClose}
            className="w-full cursor-pointer rounded-xl border border-emerald-700/60 bg-emerald-950/80 px-4 py-2.5 text-sm font-semibold text-amber-100 transition hover:border-amber-300/50 hover:bg-emerald-900/80"
          >
            Schließen
          </button>
        </div>
      </div>
    </div>
  );
}
