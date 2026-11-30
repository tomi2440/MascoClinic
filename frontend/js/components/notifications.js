/**
 * Controlador del panel desplegable de notificaciones internas (RF07).
 * Mantiene sincronizado el contador en la barra superior para todos los roles.
 */

import { TIPO_NOTIFICACION_LABELS } from "../config.js";
import { notificacionService } from "../services/notificacionService.js";
import { escapeHtml, formatDateTimeUtc } from "../utils/format.js";
import { showToast } from "./toast.js";

let cachedNotifications = [];
let pollIntervalId = null;
let dropdownOpen = false;
let outsideClickListener = null;

function getUnreadCount(list) {
  return list.filter((n) => !n.leida).length;
}

function updateBadgeDom() {
  const badge = document.getElementById("notif-unread-badge");
  if (!badge) return;
  const unread = getUnreadCount(cachedNotifications);
  if (unread > 0) {
    badge.textContent = unread > 99 ? "99+" : String(unread);
    badge.classList.remove("hidden");
  } else {
    badge.textContent = "0";
    badge.classList.add("hidden");
  }
}

function renderDropdownContent() {
  const container = document.getElementById("notif-dropdown");
  if (!container) return;

  if (!dropdownOpen) {
    container.classList.add("hidden");
    return;
  }

  container.classList.remove("hidden");
  const unread = getUnreadCount(cachedNotifications);
  const recent = cachedNotifications.slice(0, 8);

  const itemsHtml =
    recent.length === 0
      ? `<li class="notif-item text-muted text-sm">No tienes notificaciones por ahora.</li>`
      : recent
          .map(
            (n) => `
          <li class="notif-item ${n.leida ? "" : "unread"}">
            <div class="flex items-center justify-between gap-2">
              <span class="text-xs font-bold">${escapeHtml(
                TIPO_NOTIFICACION_LABELS[n.tipo] || n.tipo
              )}</span>
              <span class="text-xs text-muted">${escapeHtml(
                formatDateTimeUtc(n.fecha_creacion)
              )}</span>
            </div>
            <p class="text-sm">${escapeHtml(n.mensaje)}</p>
            ${
              !n.leida
                ? `<div class="mt-2">
                     <button type="button" class="btn btn-secondary btn-sm" data-notif-read="${n.id_notificacion}">
                       Marcar como leída
                     </button>
                   </div>`
                : `<span class="text-xs text-muted">Leída</span>`
            }
          </li>
        `
          )
          .join("");

  container.innerHTML = `
    <div class="notif-dropdown-header">
      <strong>Notificaciones (${unread} sin leer)</strong>
      <div class="flex gap-1">
        <button type="button" class="btn btn-ghost btn-sm" data-notif-refresh>Actualizar</button>
        ${
          unread > 0
            ? `<button type="button" class="btn btn-secondary btn-sm" data-notif-read-all>Leer todas</button>`
            : ""
        }
      </div>
    </div>
    <ul class="notif-list">${itemsHtml}</ul>
    <div class="notif-dropdown-footer">
      <a href="#/notificaciones" class="text-sm font-semibold" data-notif-view-all>
        Ver historial completo de notificaciones
      </a>
    </div>
  `;

  container.querySelector("[data-notif-refresh]")?.addEventListener("click", async () => {
    await notificationsController.refresh();
  });

  container.querySelector("[data-notif-read-all]")?.addEventListener("click", async () => {
    try {
      await notificacionService.marcarTodasLeidas();
      await notificationsController.refresh();
      showToast("Todas las notificaciones marcadas como leídas.", "success");
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  container.querySelectorAll("[data-notif-read]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const id = Number(btn.getAttribute("data-notif-read"));
      try {
        await notificacionService.marcarLeida(id);
        await notificationsController.refresh();
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  });

  container.querySelector("[data-notif-view-all]")?.addEventListener("click", () => {
    dropdownOpen = false;
    renderDropdownContent();
  });
}

export const notificationsController = {
  getCached() {
    return cachedNotifications;
  },

  async refresh({ silent = true } = {}) {
    try {
      const data = await notificacionService.listar();
      cachedNotifications = Array.isArray(data) ? data : [];
      updateBadgeDom();
      renderDropdownContent();
      return cachedNotifications;
    } catch (err) {
      if (!silent) {
        showToast(err.message, "error");
      }
      return cachedNotifications;
    }
  },

  mountTopbarControls() {
    const toggleBtn = document.getElementById("notif-toggle-btn");
    const wrapper = document.getElementById("notif-wrapper");
    if (!toggleBtn || !wrapper) return;

    dropdownOpen = false;
    updateBadgeDom();

    toggleBtn.addEventListener("click", async (e) => {
      e.stopPropagation();
      dropdownOpen = !dropdownOpen;
      toggleBtn.setAttribute("aria-expanded", String(dropdownOpen));
      if (dropdownOpen) {
        await this.refresh();
      } else {
        renderDropdownContent();
      }
    });

    if (outsideClickListener) {
      document.removeEventListener("click", outsideClickListener);
    }
    outsideClickListener = (e) => {
      if (dropdownOpen && !wrapper.contains(e.target)) {
        dropdownOpen = false;
        toggleBtn.setAttribute("aria-expanded", "false");
        renderDropdownContent();
      }
    };
    document.addEventListener("click", outsideClickListener);

    this.startPolling();
    this.refresh();
  },

  startPolling() {
    this.stopPolling();
    pollIntervalId = window.setInterval(() => {
      this.refresh();
    }, 60000);
  },

  stopPolling() {
    if (pollIntervalId) {
      window.clearInterval(pollIntervalId);
      pollIntervalId = null;
    }
    if (outsideClickListener) {
      document.removeEventListener("click", outsideClickListener);
      outsideClickListener = null;
    }
  },

  reset() {
    this.stopPolling();
    cachedNotifications = [];
    dropdownOpen = false;
  },
};
