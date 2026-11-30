/**
 * Vista dedicada del Panel de Notificaciones Interno (RF07).
 */

import { icons } from "../components/icons.js";
import { notificationsController } from "../components/notifications.js";
import { showToast } from "../components/toast.js";
import { TIPO_NOTIFICACION_LABELS } from "../config.js";
import { notificacionService } from "../services/notificacionService.js";
import { escapeHtml, formatDateTimeUtc } from "../utils/format.js";

function getBadgeClassForNotif(tipo) {
  switch (tipo) {
    case "cita_confirmada":
      return "badge-success";
    case "cita_cancelada":
    case "stock_agotado":
      return "badge-danger";
    case "cita_pendiente":
    case "cita_reprogramacion":
    case "stock_bajo":
      return "badge-warning";
    default:
      return "badge-info";
  }
}

export async function renderNotificacionesView(container) {
  let filter = "todas";
  let items = [];

  async function loadAndRender() {
    container.innerHTML = `<div class="loading-state"><div class="spinner"></div><p>Cargando notificaciones…</p></div>`;
    items = await notificationsController.refresh({ silent: false });
    draw();
  }

  function draw() {
    const unreadCount = items.filter((n) => !n.leida).length;
    const filtered =
      filter === "no_leidas" ? items.filter((n) => !n.leida) : items;

    container.innerHTML = `
      <div class="page-header">
        <div>
          <h2>Centro de Notificaciones</h2>
          <p>Recordatorios de citas próximas, cambios en tu agenda y alertas de inventario.</p>
        </div>
        <div class="flex flex-wrap gap-2">
          <button type="button" class="btn btn-secondary" id="notif-page-refresh">
            ${icons.refresh} Actualizar
          </button>
          <button
            type="button"
            class="btn btn-primary"
            id="notif-page-read-all"
            ${unreadCount === 0 ? "disabled" : ""}
          >
            ${icons.check} Marcar todas como leídas (${unreadCount})
          </button>
        </div>
      </div>

      <div class="tabs" role="tablist">
        <button type="button" class="tab-btn ${filter === "todas" ? "active" : ""}" data-filter="todas">
          Todas (${items.length})
        </button>
        <button type="button" class="tab-btn ${filter === "no_leidas" ? "active" : ""}" data-filter="no_leidas">
          Sin leer (${unreadCount})
        </button>
      </div>

      ${
        filtered.length === 0
          ? `<div class="card"><div class="empty-state">
               ${icons.bell}
               <h3>Sin notificaciones</h3>
               <p>${
                 filter === "no_leidas"
                   ? "Estás al día: no tienes notificaciones pendientes por leer."
                   : "Aún no se han generado notificaciones para tu cuenta."
               }</p>
             </div></div>`
          : `<div class="form-grid">
              ${filtered
                .map(
                  (n) => `
                <article class="card" style="${
                  n.leida ? "" : "border-left: 4px solid var(--color-primary);"
                }">
                  <div class="card-body flex justify-between items-center flex-wrap gap-3">
                    <div style="flex: 1; min-width: 240px;">
                      <div class="flex items-center gap-2 flex-wrap mb-3">
                        <span class="badge ${getBadgeClassForNotif(n.tipo)}">
                          ${escapeHtml(TIPO_NOTIFICACION_LABELS[n.tipo] || n.tipo)}
                        </span>
                        <span class="text-xs text-muted">
                          ${escapeHtml(formatDateTimeUtc(n.fecha_creacion))}
                        </span>
                        ${
                          n.leida
                            ? `<span class="badge badge-neutral">Leída</span>`
                            : `<span class="badge badge-info">Nueva</span>`
                        }
                      </div>
                      <p class="text-sm">${escapeHtml(n.mensaje)}</p>
                    </div>
                    ${
                      !n.leida
                        ? `<button type="button" class="btn btn-secondary btn-sm" data-read-id="${n.id_notificacion}">
                             Marcar leída
                           </button>`
                        : ""
                    }
                  </div>
                </article>
              `
                )
                .join("")}
            </div>`
      }
    `;

    container.querySelectorAll("[data-filter]").forEach((btn) => {
      btn.addEventListener("click", () => {
        filter = btn.getAttribute("data-filter");
        draw();
      });
    });

    document.getElementById("notif-page-refresh")?.addEventListener("click", loadAndRender);

    document.getElementById("notif-page-read-all")?.addEventListener("click", async () => {
      try {
        await notificacionService.marcarTodasLeidas();
        showToast("Todas las notificaciones fueron marcadas como leídas.", "success");
        await loadAndRender();
      } catch (err) {
        showToast(err.message, "error");
      }
    });

    container.querySelectorAll("[data-read-id]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const id = Number(btn.getAttribute("data-read-id"));
        try {
          await notificacionService.marcarLeida(id);
          items = await notificationsController.refresh();
          draw();
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    });
  }

  await loadAndRender();
}
