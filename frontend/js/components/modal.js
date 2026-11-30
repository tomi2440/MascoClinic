/**
 * Gestor de modales accesibles reutilizable.
 * Incluye restauración de foco al cerrar y trampa de foco con Tab / Shift+Tab.
 */

import { escapeHtml } from "../utils/format.js";

const FOCUSABLE_SELECTOR = [
  "button:not([disabled])",
  "[href]",
  'input:not([disabled]):not([type="hidden"])',
  "select:not([disabled])",
  "textarea:not([disabled])",
  '[tabindex]:not([tabindex="-1"])',
].join(", ");

let activeCleanup = null;
let openerElement = null;

function getFocusableElements(container) {
  return [...container.querySelectorAll(FOCUSABLE_SELECTOR)].filter(
    (el) => el.offsetParent !== null
  );
}

export function closeModal({ restoreFocus = true } = {}) {
  const root = document.getElementById("modal-root");
  if (root) {
    root.innerHTML = "";
  }
  if (activeCleanup) {
    activeCleanup();
    activeCleanup = null;
  }
  if (restoreFocus && openerElement) {
    const target = openerElement;
    openerElement = null;
    if (target.isConnected && typeof target.focus === "function") {
      target.focus();
    }
  } else if (restoreFocus) {
    openerElement = null;
  }
}

/**
 * Abre un modal en #modal-root y devuelve una referencia al cuerpo para enlazar eventos.
 */
export function openModal({ title, bodyHtml, footerHtml = "", size = "md", onMount = null }) {
  if (!activeCleanup && document.activeElement instanceof HTMLElement) {
    openerElement = document.activeElement;
  }

  closeModal({ restoreFocus: false });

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
        tabindex="-1"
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
  const dialog = root.querySelector(".modal-dialog");
  const closeBtns = root.querySelectorAll("[data-modal-close]");

  const onKeyDown = (e) => {
    if (e.key === "Escape") {
      closeModal();
      return;
    }

    if (e.key === "Tab") {
      const focusables = getFocusableElements(dialog);
      if (focusables.length === 0) {
        e.preventDefault();
        dialog.focus();
        return;
      }
      const first = focusables[0];
      const last = focusables[focusables.length - 1];
      if (e.shiftKey) {
        if (document.activeElement === first || !dialog.contains(document.activeElement)) {
          e.preventDefault();
          last.focus();
        }
      } else if (document.activeElement === last || !dialog.contains(document.activeElement)) {
        e.preventDefault();
        first.focus();
      }
    }
  };

  const onBackdropClick = (e) => {
    if (e.target === backdrop) {
      closeModal();
    }
  };

  closeBtns.forEach((btn) => btn.addEventListener("click", () => closeModal()));
  backdrop.addEventListener("click", onBackdropClick);
  document.addEventListener("keydown", onKeyDown);

  activeCleanup = () => {
    document.removeEventListener("keydown", onKeyDown);
  };

  if (typeof onMount === "function") {
    onMount(dialog, () => closeModal());
  }

  // Enfocar primer elemento interactivo del cuerpo si existe
  const firstInput =
    dialog.querySelector('.modal-body input:not([type="hidden"]), .modal-body select, .modal-body textarea') ||
    getFocusableElements(dialog)[0] ||
    dialog;
  firstInput?.focus();

  return dialog;
}
