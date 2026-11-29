import type { CSSProperties } from "react";

interface SnowflakeSpec {
  id: number;
  left: string;
  size: number;
  duration: string;
  delay: string;
  drift: string;
  opacity: number;
}

const SNOWFLAKES: SnowflakeSpec[] = Array.from({ length: 34 }, (_, index) => {
  const seed = (index * 37 + 13) % 100;
  const size = 4 + (index % 5) * 1.5;
  const duration = 9 + (seed % 9);
  const delay = -((index * 1.7) % 14);
  const drift = `${(index % 2 === 0 ? 1 : -1) * (14 + (seed % 28))}px`;

  return {
    id: index,
    left: `${(index * 2.95 + (seed % 7)) % 98}%`,
    size,
    duration: `${duration}s`,
    delay: `${delay.toFixed(1)}s`,
    drift,
    opacity: 0.35 + ((index % 4) * 0.15),
  };
});

/**
 * Animated falling snow overlay that stays non-interactive above the scene.
 */
export function Snowfall() {
  return (
    <div
      aria-hidden="true"
      className="pointer-events-none fixed inset-0 z-30 overflow-hidden"
    >
      {SNOWFLAKES.map((flake) => {
        const style = {
          left: flake.left,
          width: `${flake.size}px`,
          height: `${flake.size}px`,
          opacity: flake.opacity,
          "--snow-duration": flake.duration,
          "--snow-delay": flake.delay,
          "--snow-drift": flake.drift,
        } as CSSProperties;

        return (
          <span
            key={flake.id}
            style={style}
            className="animate-snowfall absolute -top-6 rounded-full bg-white shadow-[0_0_8px_rgba(255,255,255,0.75)]"
          />
        );
      })}
    </div>
  );
}
