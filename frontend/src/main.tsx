import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "driver.js/dist/driver.css";
import App from "./App";
import "./styles.css";

const rootEl = document.getElementById("root");
if (rootEl) {
  createRoot(rootEl).render(
    <StrictMode>
      <App />
    </StrictMode>,
  );
}
