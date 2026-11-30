/**
 * Sistema de notificaciones temporales tipo toast accesibles.
 */

import { escapeHtml } from "../utils/format.js";

const TOAST_DURATION_MS = 4500;

export function showToast(message, type = "info", duration = TOAST_DURATION_MS) {
  const root = document.getElementById("toast-root");
  if (!root) return;

  const toast = document.createElement("div");
  toast.className = `toast toast-${type}`;
  toast.setAttribute("role", type === "error" ? "alert" : "status");

  toast.innerHTML = `
    <div>${escapeHtml(message)}</div>
    <button type="button" class="btn-ghost btn-sm" aria-label="Cerrar notificación">✕</button>
  `;

  const remove = () => {
    toast.remove();
  };

  toast.querySelector("button")?.addEventListener("click", remove);
  root.appendChild(toast);

  if (duration > 0) {
    window.setTimeout(remove, duration);
  }
}
