interface IllustrationProps {
  className?: string;
}

/**
 * Illustrated Snowman (Schneemann) with scarf, carrot nose, and top hat.
 */
export function SnowmanSvg({ className = "h-16 w-16" }: IllustrationProps) {
  return (
    <svg viewBox="0 0 80 88" className={className} aria-hidden="true">
      <ellipse cx="40" cy="81" rx="24" ry="5" fill="#cbd5e1" opacity="0.35" />
      {/* Body */}
      <circle cx="40" cy="61" r="19" fill="#f8fafc" stroke="#cbd5e1" strokeWidth="1.5" />
      <circle cx="40" cy="36" r="13" fill="#f8fafc" stroke="#cbd5e1" strokeWidth="1.5" />
      {/* Coal buttons */}
      <circle cx="40" cy="56" r="1.8" fill="#1e293b" />
      <circle cx="40" cy="63" r="1.8" fill="#1e293b" />
      <circle cx="40" cy="70" r="1.8" fill="#1e293b" />
      {/* Scarf */}
      <path
        d="M28 45 Q40 50 52 45 L50 50 Q40 55 30 50 Z"
        fill="#be123c"
      />
      <path d="M44 47 L49 60 L43 61 L39 49 Z" fill="#e11d48" />
      {/* Eyes & Carrot nose */}
      <circle cx="35.5" cy="33" r="1.6" fill="#0f172a" />
      <circle cx="44.5" cy="33" r="1.6" fill="#0f172a" />
      <polygon points="40,35 51,37 40,39" fill="#f97316" />
      {/* Top hat */}
      <rect x="27" y="22" width="26" height="4" rx="2" fill="#1e293b" />
      <rect x="31" y="9" width="18" height="14" rx="2" fill="#1e293b" />
      <rect x="31" y="19" width="18" height="3" fill="#fbbf24" />
    </svg>
  );
}

/**
 * Illustrated Santa Claus (Nikolaus) with red coat, white beard, and hat.
 */
export function SantaSvg({ className = "h-16 w-16" }: IllustrationProps) {
  return (
    <svg viewBox="0 0 80 88" className={className} aria-hidden="true">
      <ellipse cx="40" cy="81" rx="22" ry="5" fill="#cbd5e1" opacity="0.35" />
      {/* Coat */}
      {/* Boots */}
      <ellipse cx="32" cy="77" rx="5.5" ry="3.5" fill="#1e293b" />
      <ellipse cx="48" cy="77" rx="5.5" ry="3.5" fill="#1e293b" />
      {/* Arms & Mittens */}
      <path d="M25 50 Q14 55 17 63" fill="none" stroke="#be123c" strokeWidth="7.5" strokeLinecap="round" />
      <circle cx="17" cy="63" r="4" fill="#15803d" />
      <path d="M55 50 Q66 53 64 43" fill="none" stroke="#be123c" strokeWidth="7.5" strokeLinecap="round" />
      <circle cx="64" cy="43" r="4" fill="#15803d" />
      {/* Coat Body connected to shoulders */}
      <path d="M21 72 C21 44 59 44 59 72 Z" fill="#dc2626" />
      {/* White fur hem & vertical trim */}
      <rect x="20" y="70" width="40" height="5" rx="2.5" fill="#f8fafc" />
      <rect x="37.5" y="48" width="5" height="23" rx="2" fill="#f8fafc" />
      {/* Belt & Gold Buckle */}
      <rect x="22" y="59" width="36" height="5" rx="1.5" fill="#1e293b" />
      <rect x="35.5" y="58" width="9" height="7" rx="1.5" fill="#fbbf24" />
      <rect x="37.5" y="59.8" width="5" height="3.4" rx="0.8" fill="#1e293b" />
      {/* Face */}
      <circle cx="40" cy="34" r="11.5" fill="#fed7aa" />
      {/* Fluffy Beard overlapping collar */}
      <path
        d="M27.5 36 C26.5 54 53.5 54 52.5 36 Q40 42 27.5 36 Z"
        fill="#f8fafc"
      />
      {/* Mustache */}
      <path d="M33 38 Q36.5 35.5 40 38 Q43.5 35.5 47 38" fill="none" stroke="#ffffff" strokeWidth="3" strokeLinecap="round" />
      {/* Eyes, rosy cheeks & nose */}
      <circle cx="35.5" cy="32" r="1.4" fill="#1e293b" />
      <circle cx="44.5" cy="32" r="1.4" fill="#1e293b" />
      <circle cx="32.5" cy="35.5" r="2.2" fill="#fb7185" opacity="0.55" />
      <circle cx="47.5" cy="35.5" r="2.2" fill="#fb7185" opacity="0.55" />
      <circle cx="40" cy="34.8" r="2.2" fill="#f43f5e" />
      {/* Hat */}
      <path d="M27.5 27 Q40 7 56 20 L52.5 27 Z" fill="#dc2626" />
      <rect x="26.5" y="24" width="27" height="5.5" rx="2.75" fill="#f8fafc" />
      <circle cx="57" cy="20" r="4" fill="#f8fafc" />
    </svg>
  );
}

/**
 * Illustrated Christmas Tree (Weihnachtsbaum) with golden star and ornaments.
 */
export function ChristmasTreeSvg({ className = "h-18 w-16" }: IllustrationProps) {
  return (
    <svg viewBox="0 0 80 92" className={className} aria-hidden="true">
      <ellipse cx="40" cy="86" rx="22" ry="4.5" fill="#cbd5e1" opacity="0.3" />
      <rect x="35" y="71" width="10" height="14" rx="1.5" fill="#78350f" />
      <polygon points="40,15 16,44 64,44" fill="#15803d" />
      <polygon points="40,29 13,58 67,58" fill="#166534" />
      <polygon points="40,43 10,73 70,73" fill="#14532d" />
      {/* Snow tips */}
      <path d="M40,15 L31,26 Q40,29 49,26 Z" fill="#f8fafc" opacity="0.85" />
      {/* Star */}
      <polygon
        points="40,4 42.6,10.5 49.5,11 44.2,15.5 46,22.2 40,18.5 34,22.2 35.8,15.5 30.5,11 37.4,10.5"
        fill="#fbbf24"
      />
      {/* Ornaments */}
      <circle cx="33" cy="40" r="2.6" fill="#e11d48" />
      <circle cx="47" cy="48" r="2.6" fill="#fbbf24" />
      <circle cx="29" cy="60" r="2.8" fill="#fde047" />
      <circle cx="43" cy="64" r="2.8" fill="#e11d48" />
      <circle cx="53" cy="67" r="2.4" fill="#38bdf8" />
    </svg>
  );
}

/**
 * Illustrated Snowy Cottage (verschneites Häuschen) with warm lit window.
 */
export function SnowyCottageSvg({ className = "h-16 w-18" }: IllustrationProps) {
  return (
    <svg viewBox="0 0 90 82" className={className} aria-hidden="true">
      <ellipse cx="45" cy="76" rx="34" ry="5" fill="#cbd5e1" opacity="0.3" />
      {/* Chimney */}
      <rect x="57" y="16" width="9" height="18" fill="#9f1239" />
      <path d="M55 16 Q61.5 12 68 16 Z" fill="#f8fafc" />
      {/* Walls */}
      <rect x="20" y="38" width="50" height="36" rx="2" fill="#7c2d12" />
      {/* Roof */}
      <polygon points="12,41 45,16 78,41" fill="#451a03" />
      <path
        d="M11,40 L45,14 L79,40 Q70,45 62,39 Q53,44 45,38 Q36,44 27,39 Q18,44 11,40 Z"
        fill="#f8fafc"
      />
      {/* Door & glowing window */}
      <rect x="28" y="51" width="13" height="23" rx="6" fill="#451a03" />
      <rect x="48" y="48" width="14" height="13" rx="2" fill="#fde047" />
      <line x1="55" y1="48" x2="55" y2="61" stroke="#7c2d12" strokeWidth="1.5" />
      <line x1="48" y1="54.5" x2="62" y2="54.5" stroke="#7c2d12" strokeWidth="1.5" />
    </svg>
  );
}

/**
 * Illustrated Snowy Pine (verschneite Tanne).
 */
export function PineTreeSvg({ className = "h-14 w-12" }: IllustrationProps) {
  return (
    <svg viewBox="0 0 60 76" className={className} aria-hidden="true">
      <rect x="26" y="58" width="8" height="12" fill="#78350f" />
      <polygon points="30,10 12,38 48,38" fill="#065f46" />
      <polygon points="30,24 8,58 52,58" fill="#064e3b" />
      <path d="M30,10 L21,24 Q30,27 39,24 Z" fill="#f1f5f9" opacity="0.9" />
    </svg>
  );
}

/**
 * Illustrated Christmas Angel (Weihnachtsengel).
 */
export function AngelSvg({ className = "h-16 w-16" }: IllustrationProps) {
  return (
    <svg viewBox="0 0 72 72" className={className} aria-hidden="true">
      {/* Golden Halo */}
      <ellipse
        cx="36"
        cy="12"
        rx="10"
        ry="3.2"
        fill="none"
        stroke="#fcd34d"
        strokeWidth="2.5"
      />
      {/* Left & Right Wings */}
      <path
        d="M27 32 C12 20, 6 30, 14 42 C18 47, 25 44, 28 40 Z"
        fill="#f8fafc"
        stroke="#fde68a"
        strokeWidth="1.2"
      />
      <path
        d="M45 32 C60 20, 66 30, 58 42 C54 47, 47 44, 44 40 Z"
        fill="#f8fafc"
        stroke="#fde68a"
        strokeWidth="1.2"
      />
      {/* Robe */}
      <path d="M27 33 L45 33 L51 60 Q36 64 21 60 Z" fill="#fef3c7" />
      <path d="M29 33 L43 33 L46 58 Q36 60 26 58 Z" fill="#fde68a" opacity="0.6" />
      {/* Sash */}
      <path d="M28 38 Q36 42 44 38" fill="none" stroke="#f59e0b" strokeWidth="2.2" />
      {/* Head */}
      <circle cx="36" cy="24" r="8" fill="#fed7aa" />
      {/* Hair */}
      <path d="M28 23 C28 16, 44 16, 44 23 C42 19, 30 19, 28 23 Z" fill="#d97706" />
      <circle cx="33" cy="24" r="1" fill="#1f2937" />
      <circle cx="39" cy="24" r="1" fill="#1f2937" />
      <path d="M33.5 27 Q36 29.5 38.5 27" fill="none" stroke="#b45309" strokeWidth="1.1" strokeLinecap="round" />
      {/* Golden Star */}
      <polygon
        points="36,39 38,43 42.5,43.5 39,46.5 40,51 36,48.5 32,51 33,46.5 29.5,43.5 34,43"
        fill="#fbbf24"
      />
    </svg>
  );
}

/**
 * Illustrated Santa on a Sleigh pulled by a Reindeer (Nikolaus auf Schlitten).
 */
export function SantaSleighSvg({ className = "h-16 w-44" }: IllustrationProps) {
  return (
    <svg viewBox="0 0 220 80" className={className} aria-hidden="true">
      {/* Sparkle trail */}
      <circle cx="10" cy="48" r="2.2" fill="#fde68a" opacity="0.85" />
      <circle cx="22" cy="42" r="1.6" fill="#fbbf24" opacity="0.75" />
      <circle cx="30" cy="54" r="2" fill="#fef3c7" opacity="0.8" />
      <circle cx="44" cy="47" r="1.4" fill="#fbbf24" opacity="0.65" />

      {/* Sleigh runners */}
      <path
        d="M44 64 L106 64 Q118 64 121 53"
        fill="none"
        stroke="#fbbf24"
        strokeWidth="3"
        strokeLinecap="round"
      />
      <line x1="60" y1="56" x2="58" y2="64" stroke="#fbbf24" strokeWidth="2.4" />
      <line x1="94" y1="56" x2="94" y2="64" stroke="#fbbf24" strokeWidth="2.4" />

      {/* Gift sack */}
      <ellipse cx="64" cy="42" rx="11" ry="12" fill="#15803d" />
      <rect x="59" y="31" width="10" height="4" rx="1.5" fill="#fbbf24" />

      {/* Sleigh body */}
      <path
        d="M48 40 C50 56, 62 58, 98 58 C108 58, 114 48, 112 38 L94 42 C88 48, 66 48, 56 38 Z"
        fill="#b91c1c"
        stroke="#fbbf24"
        strokeWidth="2"
      />

      {/* Santa in sleigh */}
      <circle cx="84" cy="34" r="9" fill="#dc2626" />
      <circle cx="84" cy="23" r="6.5" fill="#fed7aa" />
      <path d="M77.5 25 Q84 34 90.5 25 Z" fill="#ffffff" />
      <path d="M77 20 L84 10 L91 20 Z" fill="#dc2626" />
      <rect x="76.5" y="19" width="15" height="3.2" rx="1.5" fill="#ffffff" />
      <circle cx="84" cy="10" r="2.2" fill="#ffffff" />

      {/* Reins */}
      <path d="M92 34 Q122 40 156 38" fill="none" stroke="#fcd34d" strokeWidth="1.4" />

      {/* Reindeer */}
      <ellipse cx="166" cy="44" rx="14" ry="8" fill="#92400e" />
      {/* Legs */}
      <line x1="156" y1="49" x2="150" y2="60" stroke="#78350f" strokeWidth="2.6" strokeLinecap="round" />
      <line x1="162" y1="50" x2="160" y2="61" stroke="#78350f" strokeWidth="2.6" strokeLinecap="round" />
      <line x1="172" y1="50" x2="176" y2="60" stroke="#78350f" strokeWidth="2.6" strokeLinecap="round" />
      <line x1="176" y1="48" x2="184" y2="57" stroke="#78350f" strokeWidth="2.6" strokeLinecap="round" />
      {/* Neck & Head */}
      <path d="M175 42 L182 29 L188 32 L180 46 Z" fill="#92400e" />
      <ellipse cx="188" cy="31" rx="7" ry="5" fill="#92400e" />
      {/* Red glowing nose */}
      <circle cx="195" cy="31" r="2.5" fill="#ef4444" />
      {/* Antlers */}
      <path d="M184 26 L181 17 M181 21 L177 19 M187 26 L190 17 M189 21 L193 19" stroke="#fde68a" strokeWidth="1.6" strokeLinecap="round" />
    </svg>
  );
}
