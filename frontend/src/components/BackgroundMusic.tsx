import { useEffect, useRef } from "react";

const BG_MUSIC_URL = "/audio/christmas-bg.mp3";
const BG_MUSIC_VOLUME = 0.24;
const GESTURE_EVENTS = ["pointerdown", "touchstart", "keydown", "click"] as const;

function setMediaSessionState(state: MediaSessionPlaybackState): void {
  try {
    if ("mediaSession" in navigator) {
      navigator.mediaSession.playbackState = state;
    }
  } catch {
    // Ignore unsupported Media Session API implementations.
  }
}

/**
 * Plays open-source Christmas background music automatically in a gentle loop
 * while the app/PWA is visible, and pauses immediately when hidden or closed.
 */
export function BackgroundMusic() {
  const audioRef = useRef<HTMLAudioElement | null>(null);

  useEffect(() => {
    const audio = audioRef.current;
    if (!audio) return;

    audio.volume = BG_MUSIC_VOLUME;
    let disposed = false;
    let started = false;
    let shouldResumeWhenVisible = false;

    const addGestureListeners = () => {
      for (const evt of GESTURE_EVENTS) {
        window.addEventListener(evt, tryStart, true);
      }
    };

    const removeGestureListeners = () => {
      for (const evt of GESTURE_EVENTS) {
        window.removeEventListener(evt, tryStart, true);
      }
    };

    const pausePlayback = (mediaState: MediaSessionPlaybackState) => {
      if (!audio.paused) {
        shouldResumeWhenVisible = true;
        audio.pause();
      }
      setMediaSessionState(mediaState);
    };

    const tryStart = () => {
      if (disposed || document.hidden) return;
      if (started && !audio.paused) return;

      const playPromise = audio.play();
      if (playPromise && typeof playPromise.then === "function") {
        playPromise
          .then(() => {
            if (disposed || document.hidden) {
              shouldResumeWhenVisible = !disposed;
              audio.pause();
              setMediaSessionState("paused");
              return;
            }
            started = true;
            removeGestureListeners();
            setMediaSessionState("playing");
          })
          .catch(() => {
            // Browser blocked autoplay until user gesture; keep listeners active.
            addGestureListeners();
          });
      } else {
        started = true;
        removeGestureListeners();
        setMediaSessionState("playing");
      }
    };

    const handleVisibilityChange = () => {
      if (document.hidden) {
        pausePlayback("paused");
      } else if (shouldResumeWhenVisible) {
        shouldResumeWhenVisible = false;
        tryStart();
      }
    };

    const handlePageHide = (event: PageTransitionEvent) => {
      pausePlayback(event.persisted ? "paused" : "none");
      if (!event.persisted) {
        shouldResumeWhenVisible = false;
      }
    };

    const handleFreeze = () => {
      pausePlayback("paused");
    };

    const handleBeforeUnload = () => {
      pausePlayback("none");
      shouldResumeWhenVisible = false;
    };

    const handlePageShow = () => {
      if (!document.hidden && (!started || shouldResumeWhenVisible)) {
        shouldResumeWhenVisible = false;
        tryStart();
      }
    };

    addGestureListeners();
    tryStart();

    document.addEventListener("visibilitychange", handleVisibilityChange);
    document.addEventListener("freeze", handleFreeze);
    window.addEventListener("pagehide", handlePageHide);
    window.addEventListener("beforeunload", handleBeforeUnload);
    window.addEventListener("pageshow", handlePageShow);

    return () => {
      disposed = true;
      removeGestureListeners();
      document.removeEventListener("visibilitychange", handleVisibilityChange);
      document.removeEventListener("freeze", handleFreeze);
      window.removeEventListener("pagehide", handlePageHide);
      window.removeEventListener("beforeunload", handleBeforeUnload);
      window.removeEventListener("pageshow", handlePageShow);
      audio.pause();
      setMediaSessionState("none");
    };
  }, []);

  return (
    <audio
      ref={audioRef}
      src={BG_MUSIC_URL}
      loop
      preload="auto"
      aria-hidden="true"
    />
  );
}
