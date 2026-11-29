import { useEffect, useRef } from "react";

const BG_MUSIC_URL = "/audio/christmas-bg.mp3";
const BG_MUSIC_VOLUME = 0.24;

/**
 * Plays open-source Christmas background music automatically in a gentle loop.
 * Attempts immediate playback on mount and falls back to starting on the first
 * user gesture if browser autoplay policy blocks unmuted audio initially.
 */
export function BackgroundMusic() {
  const audioRef = useRef<HTMLAudioElement | null>(null);

  useEffect(() => {
    const audio = audioRef.current;
    if (!audio) return;

    audio.volume = BG_MUSIC_VOLUME;
    let started = false;

    const removeGestureListeners = () => {
      window.removeEventListener("pointerdown", tryStart, true);
      window.removeEventListener("touchstart", tryStart, true);
      window.removeEventListener("keydown", tryStart, true);
      window.removeEventListener("click", tryStart, true);
    };

    const tryStart = () => {
      if (started) return;
      const playPromise = audio.play();
      if (playPromise && typeof playPromise.then === "function") {
        playPromise
          .then(() => {
            started = true;
            removeGestureListeners();
          })
          .catch(() => {
            // Browser blocked autoplay until user gesture; keep listeners active.
          });
      }
    };

    tryStart();
    window.addEventListener("pointerdown", tryStart, true);
    window.addEventListener("touchstart", tryStart, true);
    window.addEventListener("keydown", tryStart, true);
    window.addEventListener("click", tryStart, true);

    return () => {
      removeGestureListeners();
      audio.pause();
    };
  }, []);

  return (
    <audio
      ref={audioRef}
      src={BG_MUSIC_URL}
      loop
      autoPlay
      preload="auto"
      aria-hidden="true"
    />
  );
}
