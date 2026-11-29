import { useEffect, useRef } from "react";

interface WinCelebrationProps {
  triggerKey: number;
}

interface Particle {
  x: number;
  y: number;
  vx: number;
  vy: number;
  size: number;
  color: string;
  rotation: number;
  rotationSpeed: number;
  kind: "confetti" | "star" | "spark";
  life: number;
  maxLife: number;
}

const FESTIVE_COLORS = [
  "#fbbf24", // warm gold
  "#fde68a", // champagne gold
  "#f43f5e", // festive crimson
  "#34d399", // pine emerald
  "#ffffff", // snow white
  "#f59e0b", // amber
];

function drawStar(
  ctx: CanvasRenderingContext2D,
  radius: number,
  spikes = 5,
): void {
  const outer = radius;
  const inner = radius * 0.45;
  ctx.beginPath();
  for (let i = 0; i < spikes * 2; i += 1) {
    const r = i % 2 === 0 ? outer : inner;
    const angle = (i * Math.PI) / spikes - Math.PI / 2;
    const x = Math.cos(angle) * r;
    const y = Math.sin(angle) * r;
    if (i === 0) {
      ctx.moveTo(x, y);
    } else {
      ctx.lineTo(x, y);
    }
  }
  ctx.closePath();
  ctx.fill();
}

function createBurst(
  originX: number,
  originY: number,
  count: number,
  speedScale: number,
): Particle[] {
  const particles: Particle[] = [];
  for (let i = 0; i < count; i += 1) {
    const angle = Math.random() * Math.PI * 2;
    const speed = (3.4 + Math.random() * 9.5) * speedScale;
    const roll = Math.random();
    const kind: Particle["kind"] =
      roll < 0.55 ? "confetti" : roll < 0.82 ? "star" : "spark";

    particles.push({
      x: originX,
      y: originY,
      vx: Math.cos(angle) * speed,
      vy: Math.sin(angle) * speed - 2.6 * speedScale,
      size: kind === "confetti" ? 6 + Math.random() * 6 : 4 + Math.random() * 5,
      color: FESTIVE_COLORS[Math.floor(Math.random() * FESTIVE_COLORS.length)],
      rotation: Math.random() * Math.PI * 2,
      rotationSpeed: (Math.random() - 0.5) * 0.28,
      kind,
      life: 0,
      maxLife: 56 + Math.random() * 32,
    });
  }
  return particles;
}

/**
 * Full-screen festive confetti, star, and firework burst overlay
 * triggered whenever a winning ticket is found.
 */
export function WinCelebration({ triggerKey }: WinCelebrationProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    if (triggerKey <= 0) return;
    if (
      typeof window !== "undefined" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches
    ) {
      return;
    }

    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    let width = window.innerWidth;
    let height = window.innerHeight;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);

    const resize = () => {
      width = window.innerWidth;
      height = window.innerHeight;
      canvas.width = Math.floor(width * dpr);
      canvas.height = Math.floor(height * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    };
    resize();
    window.addEventListener("resize", resize);

    const particles: Particle[] = [
      ...createBurst(width * 0.5, height * 0.35, 70, 1.15),
      ...createBurst(width * 0.2, height * 0.45, 45, 0.95),
      ...createBurst(width * 0.8, height * 0.45, 45, 0.95),
    ];

    const secondWaveTimer = window.setTimeout(() => {
      particles.push(
        ...createBurst(width * 0.35, height * 0.25, 40, 1.05),
        ...createBurst(width * 0.65, height * 0.25, 40, 1.05),
      );
    }, 180);

    let frameId = 0;
    let lastTime = performance.now();

    const tick = (now: number) => {
      const step = Math.min((now - lastTime) / 16.667, 2.5);
      lastTime = now;

      ctx.clearRect(0, 0, width, height);

      for (let i = particles.length - 1; i >= 0; i -= 1) {
        const p = particles[i];
        p.life += step;
        if (p.life >= p.maxLife) {
          particles.splice(i, 1);
          continue;
        }

        const drag = Math.pow(0.98, step);
        p.vx *= drag;
        p.vy = p.vy * drag + 0.22 * step;
        p.x += p.vx * step;
        p.y += p.vy * step;
        p.rotation += p.rotationSpeed * step;

        const progress = p.life / p.maxLife;
        const alpha = progress > 0.6 ? Math.max(0, (1 - progress) / 0.4) : 1;

        ctx.save();
        ctx.globalAlpha = alpha;
        ctx.translate(p.x, p.y);
        ctx.rotate(p.rotation);
        ctx.fillStyle = p.color;

        if (p.kind === "confetti") {
          const flutter = Math.cos(p.life * 0.22);
          ctx.fillRect(-p.size / 2, (-p.size * flutter) / 3, p.size, p.size * 0.55);
        } else if (p.kind === "star") {
          ctx.shadowColor = p.color;
          ctx.shadowBlur = 8;
          drawStar(ctx, p.size * 0.75);
        } else {
          ctx.shadowColor = p.color;
          ctx.shadowBlur = 10;
          ctx.beginPath();
          ctx.arc(0, 0, p.size * 0.38, 0, Math.PI * 2);
          ctx.fill();
        }

        ctx.restore();
      }

      if (particles.length > 0) {
        frameId = window.requestAnimationFrame(tick);
      } else {
        ctx.clearRect(0, 0, width, height);
      }
    };

    frameId = window.requestAnimationFrame(tick);

    return () => {
      window.clearTimeout(secondWaveTimer);
      window.cancelAnimationFrame(frameId);
      window.removeEventListener("resize", resize);
      ctx.clearRect(0, 0, width, height);
    };
  }, [triggerKey]);

  return (
    <canvas
      ref={canvasRef}
      aria-hidden="true"
      className="pointer-events-none fixed inset-0 z-[60] h-full w-full"
    />
  );
}
