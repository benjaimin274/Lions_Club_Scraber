import type { CSSProperties } from "react";

interface BulbSpec {
  x: number;
  y: number;
  color: string;
  glow: string;
  duration: string;
  delay: string;
}

const BULB_PALETTE = [
  { color: "#fbbf24", glow: "rgba(251, 191, 36, 0.85)" }, // Gold
  { color: "#e11d48", glow: "rgba(225, 29, 72, 0.8)" },   // Cranberry
  { color: "#fde68a", glow: "rgba(253, 230, 138, 0.85)" }, // Warm white
  { color: "#34d399", glow: "rgba(52, 211, 153, 0.75)" }, // Pine emerald
];

const BULBS: BulbSpec[] = Array.from({ length: 15 }, (_, index) => {
  const x = 18 + index * 54;
  // Gentle scalloped garland curve
  const wave = Math.sin((index / 14) * Math.PI * 3) * 7 + (index % 2 === 0 ? 4 : 0);
  const y = 14 + Math.abs(wave);
  const palette = BULB_PALETTE[index % BULB_PALETTE.length];

  return {
    x,
    y,
    color: palette.color,
    glow: palette.glow,
    duration: `${2.1 + (index % 4) * 0.45}s`,
    delay: `${(index * 0.23).toFixed(2)}s`,
  };
});

/**
 * Twinkling fairy-lights garland anchored at the top of the viewport.
 */
export function FairyLights() {
  return (
    <div
      aria-hidden="true"
      className="pointer-events-none relative z-20 w-full overflow-hidden select-none"
    >
      <svg
        viewBox="0 0 800 36"
        preserveAspectRatio="none"
        className="h-9 w-full sm:h-10"
      >
        <path
          d="M0,8 Q133,26 266,10 T532,12 T800,8"
          fill="none"
          stroke="#133a31"
          strokeWidth="2.5"
        />
        {BULBS.map((bulb, index) => {
          const style = {
            "--twinkle-duration": bulb.duration,
            "--twinkle-delay": bulb.delay,
            transformOrigin: `${bulb.x}px ${bulb.y}px`,
          } as CSSProperties;

          return (
            <g key={index} style={style} className="animate-twinkle">
              <rect
                x={bulb.x - 2.2}
                y={bulb.y - 6}
                width="4.4"
                height="4.5"
                rx="1"
                fill="#1f2937"
              />
              <circle
                cx={bulb.x}
                cy={bulb.y + 2}
                r="7.5"
                fill={bulb.glow}
                opacity="0.32"
              />
              <ellipse
                cx={bulb.x}
                cy={bulb.y + 2}
                rx="4.2"
                ry="5.5"
                fill={bulb.color}
              />
            </g>
          );
        })}
      </svg>
    </div>
  );
}
