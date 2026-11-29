import type { CSSProperties } from "react";
import type { ReactNode } from "react";
import type { DoorState } from "../types/api";
import { AdventDoor } from "./AdventDoor";
import {
  AngelSvg,
  ChristmasTreeSvg,
  SantaSvg,
  SnowmanSvg,
  SnowyCottageSvg,
} from "./ChristmasIllustrations";

interface WinterVillagePathProps {
  doors: DoorState[];
  onCheckDay: (day: number) => void;
}

interface PathSegment {
  days: number[];
  alignment: string;
  decorationSide: "left" | "right";
  illustration: ReactNode;
}

const PATH_SEGMENTS: PathSegment[] = [
  {
    days: [1, 2],
    alignment: "justify-start pl-2 sm:pl-6",
    decorationSide: "right",
    illustration: <SnowyCottageSvg className="h-16 w-20 sm:h-20 sm:w-24" />,
  },
  {
    days: [3, 4, 5],
    alignment: "justify-center",
    decorationSide: "left",
    illustration: (
      <div
        className="animate-angel-float"
        style={{ "--angel-duration": "4.2s", "--angel-delay": "0s" } as CSSProperties}
      >
        <AngelSvg className="h-14 w-14 sm:h-16 sm:w-16" />
      </div>
    ),
  },
  {
    days: [6, 7],
    alignment: "justify-end pr-2 sm:pr-6",
    decorationSide: "left",
    illustration: <SantaSvg className="h-16 w-16 sm:h-20 sm:w-20" />,
  },
  {
    days: [8, 9, 10],
    alignment: "justify-center",
    decorationSide: "right",
    illustration: <SnowmanSvg className="h-16 w-16 sm:h-20 sm:w-20" />,
  },
  {
    days: [11, 12],
    alignment: "justify-start pl-3 sm:pl-8",
    decorationSide: "right",
    illustration: <ChristmasTreeSvg className="h-18 w-16 sm:h-22 sm:w-20" />,
  },
  {
    days: [13, 14, 15],
    alignment: "justify-center",
    decorationSide: "left",
    illustration: <SnowyCottageSvg className="h-16 w-20 sm:h-20 sm:w-24" />,
  },
  {
    days: [16, 17],
    alignment: "justify-end pr-3 sm:pr-8",
    decorationSide: "left",
    illustration: (
      <div
        className="animate-angel-float"
        style={{ "--angel-duration": "4.5s", "--angel-delay": "0.6s" } as CSSProperties}
      >
        <AngelSvg className="h-16 w-16 -scale-x-100 sm:h-20 sm:w-20" />
      </div>
    ),
  },
  {
    days: [18, 19, 20],
    alignment: "justify-center",
    decorationSide: "right",
    illustration: <SnowmanSvg className="h-16 w-16 sm:h-20 sm:w-20" />,
  },
  {
    days: [21, 22],
    alignment: "justify-start pl-2 sm:pl-6",
    decorationSide: "right",
    illustration: <SantaSvg className="h-16 w-16 sm:h-20 sm:w-20" />,
  },
  {
    days: [23, 24],
    alignment: "justify-center",
    decorationSide: "left",
    illustration: (
      <div className="flex items-end gap-1">
        <ChristmasTreeSvg className="h-20 w-18 sm:h-24 sm:w-22" />
        <div
          className="animate-angel-float -ml-3 mb-4"
          style={{ "--angel-duration": "4.8s", "--angel-delay": "1.2s" } as CSSProperties}
        >
          <AngelSvg className="h-12 w-12 sm:h-14 sm:w-14" />
        </div>
      </div>
    ),
  },
];

/**
 * Snowy winter-village walk containing all 24 organically offset Advent doors
 * accompanied by illustrated Christmas figures along the winding path.
 */
export function WinterVillagePath({ doors, onCheckDay }: WinterVillagePathProps) {
  const doorByDay = new Map(doors.map((door) => [door.day, door]));

  return (
    <section
      aria-label="Adventskalender Winterweg"
      className="relative mx-auto w-full max-w-2xl rounded-3xl border border-emerald-800/45 bg-gradient-to-b from-emerald-950/55 via-[#071f1d]/80 to-slate-950/90 px-3 py-6 shadow-2xl shadow-black/50 backdrop-blur-sm sm:px-6 sm:py-8"
    >
      {/* Winding snowy trail backdrop */}
      <svg
        aria-hidden="true"
        viewBox="0 0 400 1200"
        preserveAspectRatio="none"
        className="pointer-events-none absolute inset-0 h-full w-full opacity-20"
      >
        <path
          d="M110,30 C280,140 80,260 220,380 C340,490 90,620 210,740 C330,860 100,980 205,1160"
          fill="none"
          stroke="#e2e8f0"
          strokeWidth="36"
          strokeLinecap="round"
          strokeDasharray="12 18"
        />
      </svg>

      <div className="relative z-10 flex flex-col gap-5 sm:gap-6">
        {PATH_SEGMENTS.map((segment, rowIndex) => {
          const rowDoors = segment.days
            .map((day) => doorByDay.get(day))
            .filter((door): door is DoorState => door !== undefined);

          return (
            <div
              key={rowIndex}
              className={`flex items-center gap-3 sm:gap-5 ${segment.alignment}`}
            >
              {segment.decorationSide === "left" && (
                <div className="shrink-0 drop-shadow-[0_6px_12px_rgba(0,0,0,0.45)]">
                  {segment.illustration}
                </div>
              )}

              <div className="flex flex-wrap items-center justify-center gap-3 sm:gap-4">
                {rowDoors.map((door, idx) => (
                  <div
                    key={door.day}
                    className={idx % 2 === 1 ? "translate-y-1.5 sm:translate-y-2" : ""}
                  >
                    <AdventDoor door={door} onCheckDay={onCheckDay} />
                  </div>
                ))}
              </div>

              {segment.decorationSide === "right" && (
                <div className="shrink-0 drop-shadow-[0_6px_12px_rgba(0,0,0,0.45)]">
                  {segment.illustration}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </section>
  );
}
