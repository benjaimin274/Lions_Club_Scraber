/**
 * Web Audio API sound helpers for gentle Advent door chimes and win chords.
 * Fails silently if Web Audio is unavailable or blocked by browser policy.
 */

let sharedAudioCtx: AudioContext | null = null;

function getAudioContext(): AudioContext | null {
  if (typeof window === "undefined") {
    return null;
  }
  const AudioCtx =
    window.AudioContext ??
    (window as Window & { webkitAudioContext?: typeof AudioContext })
      .webkitAudioContext;
  if (!AudioCtx) {
    return null;
  }
  if (!sharedAudioCtx) {
    sharedAudioCtx = new AudioCtx();
  }
  if (sharedAudioCtx.state === "suspended") {
    void sharedAudioCtx.resume().catch(() => {});
  }
  return sharedAudioCtx;
}

function playTone(
  ctx: AudioContext,
  frequency: number,
  startOffset: number,
  duration: number,
  peakGain: number,
  type: OscillatorType = "sine",
): void {
  const now = ctx.currentTime + startOffset;
  const osc = ctx.createOscillator();
  const gain = ctx.createGain();

  osc.type = type;
  osc.frequency.setValueAtTime(frequency, now);

  gain.gain.setValueAtTime(0.0001, now);
  gain.gain.exponentialRampToValueAtTime(peakGain, now + 0.02);
  gain.gain.exponentialRampToValueAtTime(0.0001, now + duration);

  osc.connect(gain);
  gain.connect(ctx.destination);

  osc.start(now);
  osc.stop(now + duration + 0.02);
}

/**
 * Plays a soft two-note chime when an Advent door opens.
 */
export function playDoorChime(): void {
  try {
    const ctx = getAudioContext();
    if (!ctx) return;
    // Gentle C5 -> G5 chime
    playTone(ctx, 523.25, 0, 0.24, 0.08, "sine");
    playTone(ctx, 783.99, 0.08, 0.34, 0.07, "triangle");
  } catch {
    // Ignore audio errors
  }
}

/**
 * Plays a warm celebratory chord when a winning ticket is found.
 */
export function playWinChord(): void {
  try {
    const ctx = getAudioContext();
    if (!ctx) return;
    // Warm C major arpeggiated chord (C5, E5, G5, C6)
    playTone(ctx, 523.25, 0.0, 0.55, 0.07, "triangle");
    playTone(ctx, 659.25, 0.07, 0.55, 0.07, "triangle");
    playTone(ctx, 783.99, 0.14, 0.6, 0.07, "sine");
    playTone(ctx, 1046.5, 0.22, 0.75, 0.08, "sine");
  } catch {
    // Ignore audio errors
  }
}
