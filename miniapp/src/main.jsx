import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import "./styles.css";

function mountApp() {
  let mountEl = document.getElementById("app") || document.getElementById("root");
  if (!mountEl) {
    mountEl = document.createElement("div");
    mountEl.id = "app";
    document.body.appendChild(mountEl);
  }
  ReactDOM.createRoot(mountEl).render(
    <React.StrictMode>
      <App />
    </React.StrictMode>
  );
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", mountApp);
} else {
  mountApp();
}
