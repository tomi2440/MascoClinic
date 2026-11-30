/**
 * Gestor de modales accesibles reutilizable.
 */

import { escapeHtml } from "../utils/format.js";

let activeCleanup = null;

export function closeModal() {
  const root = document.getElementById("modal-root");
  if (root) {
    root.innerHTML = "";
  }
  if (activeCleanup) {
    activeCleanup();
    activeCleanup = null;
  }
}

/**
 * Abre un modal en #modal-root y devuelve una referencia al cuerpo para enlazar eventos.
 */
export function openModal({ title, bodyHtml, footerHtml = "", size = "md", onMount = null }) {
  closeModal();

  const root = document.getElementById("modal-root");
  if (!root) return null;

  const sizeClass = size === "lg" ? "modal-lg" : "";
  root.innerHTML = `
    <div class="modal-backdrop" role="presentation" data-modal-backdrop>
      <div
        class="modal-dialog ${sizeClass}"
        role="dialog"
        aria-modal="true"
        aria-labelledby="modal-title"
      >
        <div class="modal-header">
          <h3 id="modal-title">${escapeHtml(title)}</h3>
          <button type="button" class="btn-ghost btn-sm" data-modal-close aria-label="Cerrar ventana">✕</button>
        </div>
        <div class="modal-body">${bodyHtml}</div>
        ${footerHtml ? `<div class="modal-footer">${footerHtml}</div>` : ""}
      </div>
    </div>
  `;

  const backdrop = root.querySelector("[data-modal-backdrop]");
  const closeBtns = root.querySelectorAll("[data-modal-close]");

  const onKeyDown = (e) => {
    if (e.key === "Escape") {
      closeModal();
    }
  };

  const onBackdropClick = (e) => {
    if (e.target === backdrop) {
      closeModal();
    }
  };

  closeBtns.forEach((btn) => btn.addEventListener("click", closeModal));
  backdrop.addEventListener("click", onBackdropClick);
  document.addEventListener("keydown", onKeyDown);

  activeCleanup = () => {
    document.removeEventListener("keydown", onKeyDown);
  };

  const dialog = root.querySelector(".modal-dialog");
  if (typeof onMount === "function") {
    onMount(dialog, closeModal);
  }

  // Enfocar primer elemento interactivo del cuerpo si existe
  const firstInput = dialog.querySelector("input, select, textarea, button");
  firstInput?.focus();

  return dialog;
}
