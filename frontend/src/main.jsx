import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "./index.css";
import App from "./App";
import { ExecutionProvider } from "./context/ExecutionContext";

createRoot(document.getElementById("root")).render(
  <StrictMode>
    <ExecutionProvider>
      <App />
    </ExecutionProvider>
  </StrictMode>
);