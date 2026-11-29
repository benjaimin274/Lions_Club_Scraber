import { useCallback, useEffect, useRef, useState } from "react";
import type { CSSProperties } from "react";
import { SantaSleighSvg } from "./ChristmasIllustrations";

interface SleighFlight {
  id: number;
  dir: 1 | -1;
  x0: string;
  x1: string;
  x2: string;
  x3: string;
  y0: string;
  y1: string;
  y2: string;
  y3: string;
  duration: string;
}

function randomBetween(min: number, max: number): number {
  return min + Math.random() * (max - min);
}

function createRandomFlight(id: number): SleighFlight {
  const leftToRight = Math.random() >= 0.45;
  const yStart = randomBetween(8, 76);
  const yEnd = randomBetween(8, 76);
  const yMid1 = Math.max(6, Math.min(82, (yStart * 2 + yEnd) / 3 + randomBetween(-16, 16)));
  const yMid2 = Math.max(6, Math.min(82, (yStart + yEnd * 2) / 3 + randomBetween(-16, 16)));
  const durationSec = randomBetween(9.5, 15).toFixed(1);

  return {
    id,
    dir: leftToRight ? 1 : -1,
    x0: leftToRight ? "-240px" : "calc(100vw + 240px)",
    x1: leftToRight ? "30vw" : "68vw",
    x2: leftToRight ? "68vw" : "30vw",
    x3: leftToRight ? "calc(100vw + 240px)" : "-240px",
    y0: `${yStart.toFixed(1)}vh`,
    y1: `${yMid1.toFixed(1)}vh`,
    y2: `${yMid2.toFixed(1)}vh`,
    y3: `${yEnd.toFixed(1)}vh`,
    duration: `${durationSec}s`,
  };
}

/**
 * Non-interactive full-viewport overlay where Santa's sleigh flies across
 * randomized diagonal/wavy paths and directions on every pass.
 */
export function SantaSleighFlyover() {
  const [flight, setFlight] = useState<SleighFlight | null>(() =>
    createRandomFlight(1),
  );
  const nextIdRef = useRef(2);
  const timerRef = useRef<number | null>(null);

  useEffect(() => {
    return () => {
      if (timerRef.current !== null) {
        window.clearTimeout(timerRef.current);
      }
    };
  }, []);

  const handleFlightEnd = useCallback(() => {
    setFlight(null);
    const pauseMs = Math.round(randomBetween(700, 2400));
    timerRef.current = window.setTimeout(() => {
      const id = nextIdRef.current;
      nextIdRef.current += 1;
      setFlight(createRandomFlight(id));
    }, pauseMs);
  }, []);

  if (!flight) {
    return null;
  }

  return (
    <div
      aria-hidden="true"
      className="pointer-events-none fixed inset-0 z-20 overflow-hidden"
    >
      <div
        key={flight.id}
        onAnimationEnd={handleFlightEnd}
        className="animate-sleigh-fly absolute left-0 top-0 will-change-transform"
        style={
          {
            "--sleigh-dir": flight.dir,
            "--sleigh-x0": flight.x0,
            "--sleigh-x1": flight.x1,
            "--sleigh-x2": flight.x2,
            "--sleigh-x3": flight.x3,
            "--sleigh-y0": flight.y0,
            "--sleigh-y1": flight.y1,
            "--sleigh-y2": flight.y2,
            "--sleigh-y3": flight.y3,
            "--sleigh-duration": flight.duration,
          } as CSSProperties
        }
      >
        <SantaSleighSvg className="h-14 w-40 drop-shadow-[0_4px_12px_rgba(251,191,36,0.35)] sm:h-18 sm:w-48" />
      </div>
    </div>
  );
}
