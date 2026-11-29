import { useEffect, useState } from "react";
import {
  AlertTriangle,
  Check,
  Gift,
  Loader2,
  Lock,
  SearchCheck,
  Sparkles,
} from "lucide-react";
import type { DoorState } from "../types/api";

interface AdventDoorProps {
  door: DoorState;
  onCheckDay: (day: number) => void;
}

/**
 * Icon-only Advent calendar door button with strict availability lock,
 * festive opening animation, and distinct visual state per check result.
 */
export function AdventDoor({ door, onCheckDay }: AdventDoorProps) {
  const [isOpening, setIsOpening] = useState(false);
  const isLocked = !door.available || door.status === "unavailable";
  const isDisabled = isLocked || door.loading;

  useEffect(() => {
    if (!isOpening) return;
    const timer = window.setTimeout(() => setIsOpening(false), 380);
    return () => window.clearTimeout(timer);
  }, [isOpening]);

  const handleClick = () => {
    setIsOpening(true);
    onCheckDay(door.day);
  };

  const baseClasses =
    "group relative flex h-[86px] w-[86px] sm:h-[94px] sm:w-[94px] flex-col items-center justify-center rounded-2xl border transition-all duration-200 select-none focus:outline-none focus-visible:ring-2 focus-visible:ring-amber-300";

  let stateClasses = "";
  if (isLocked) {
    stateClasses =
      "cursor-not-allowed border-slate-700/70 bg-slate-900/70 text-slate-500 opacity-75";
  } else if (door.status === "won") {
    stateClasses =
      "animate-gold-glow cursor-pointer border-amber-300 bg-gradient-to-br from-amber-500/35 via-amber-700/40 to-rose-900/50 text-amber-100 hover:scale-105 active:scale-95";
  } else if (door.status === "no_win") {
    stateClasses =
      "cursor-pointer border-emerald-700/60 bg-emerald-950/75 text-emerald-200/90 hover:border-emerald-500/70 hover:bg-emerald-900/70 active:scale-95";
  } else if (door.status === "text_match") {
    stateClasses =
      "cursor-pointer border-amber-400/80 bg-amber-950/70 text-amber-200 hover:scale-105 active:scale-95";
  } else if (door.status === "error") {
    stateClasses =
      "cursor-pointer border-rose-500/80 bg-rose-950/75 text-rose-200 hover:scale-105 active:scale-95";
  } else {
    // unchecked & available
    stateClasses =
      "cursor-pointer border-amber-400/45 bg-gradient-to-br from-emerald-900/90 via-emerald-950/95 to-teal-950 text-amber-50 shadow-lg shadow-black/35 hover:scale-105 hover:border-amber-300/80 active:scale-95";
  }

  const renderIcon = () => {
    if (door.loading) {
      return <Loader2 className="h-5 w-5 animate-spin text-amber-300" />;
    }
    if (isLocked) {
      return <Lock className="h-4 w-4 text-slate-500" />;
    }
    switch (door.status) {
      case "won":
        return <Sparkles className="h-5 w-5 text-amber-300" />;
      case "no_win":
        return <Check className="h-5 w-5 text-emerald-400" />;
      case "text_match":
        return <SearchCheck className="h-5 w-5 text-amber-300" />;
      case "error":
        return <AlertTriangle className="h-5 w-5 text-rose-400" />;
      default:
        return (
          <Gift className="h-5 w-5 text-amber-300/90 transition-transform group-hover:rotate-6" />
        );
    }
  };

  const stateLabel = isLocked
    ? `Türchen ${door.day} noch nicht verfügbar`
    : `Türchen ${door.day} prüfen (${door.status})`;

  return (
    <button
      type="button"
      disabled={isDisabled}
      aria-label={stateLabel}
      aria-disabled={isDisabled}
      onClick={handleClick}
      className={`${baseClasses} ${stateClasses} ${isOpening ? "animate-door-open" : ""}`}
    >
      {/* Frosted snow cap on top edge */}
      <span
        aria-hidden="true"
        className="pointer-events-none absolute -top-1 left-3 right-3 h-1.5 rounded-full bg-white/30 blur-[0.5px]"
      />

      {/* Win count badge */}
      {door.status === "won" && door.wins.length > 0 && (
        <span className="absolute -top-2 -right-2 flex h-6 min-w-6 items-center justify-center rounded-full border border-amber-200 bg-amber-400 px-1.5 text-xs font-extrabold text-slate-950 shadow-md">
          {door.wins.length}
        </span>
      )}

      <span className="font-festive text-2xl font-bold leading-none tracking-tight">
        {door.day}
      </span>
      <span className="mt-1.5 flex items-center justify-center">{renderIcon()}</span>
    </button>
  );
}
