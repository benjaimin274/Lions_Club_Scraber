import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "./index.css";
import App from "./App";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);

if (import.meta.env.PROD && "serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    try {
      void navigator.serviceWorker.register("/sw.js").catch(() => {
        // Silently ignore registration failures in restricted contexts.
      });
    } catch {
      // Silently ignore synchronous registration failures.
    }
  });
}
