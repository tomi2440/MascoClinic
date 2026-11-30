/**
 * Calendario gráfico mensual interactivo reutilizable (RF02, RF06).
 * Diferencia visualmente citas: pendiente, confirmada, completada y cancelada.
 */

import { ESTADO_CITA_LABELS } from "../config.js";
import {
  escapeHtml,
  formatTimeUtc,
  todayUtcDateKey,
  toUtcDateKey,
} from "../utils/format.js";
import { icons } from "./icons.js";

const WEEKDAYS = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"];
const MONTH_NAMES = [
  "enero",
  "febrero",
  "marzo",
  "abril",
  "mayo",
  "junio",
  "julio",
  "agosto",
  "septiembre",
  "octubre",
  "noviembre",
  "diciembre",
];

export function createCalendarComponent(container, { appointments = [], selectedDate = null, onSelectDate = null } = {}) {
  const now = new Date();
  let viewYear = now.getUTCFullYear();
  let viewMonth = now.getUTCMonth();
  let currentSelectedDate = selectedDate;
  let currentAppointments = appointments;

  function groupByDate(list) {
    const map = new Map();
    list.forEach((cita) => {
      const key = toUtcDateKey(cita.fecha_hora_cita);
      if (!key) return;
      if (!map.has(key)) map.set(key, []);
      map.get(key).push(cita);
    });
    return map;
  }

  function render() {
    const todayKey = todayUtcDateKey();
    const byDate = groupByDate(currentAppointments);

    const firstDay = new Date(Date.UTC(viewYear, viewMonth, 1));
    // Convertir domingo (0) a índice 6 (lunes = 0)
    const startOffset = (firstDay.getUTCDay() + 6) % 7;
    const daysInMonth = new Date(Date.UTC(viewYear, viewMonth + 1, 0)).getUTCDate();
    const totalCells = Math.ceil((startOffset + daysInMonth) / 7) * 7;

    let cellsHtml = "";
    for (let i = 0; i < totalCells; i++) {
      const dayNumber = i - startOffset + 1;
      const cellDate = new Date(Date.UTC(viewYear, viewMonth, dayNumber));
      const dateKey = toUtcDateKey(cellDate);
      const isCurrentMonth = cellDate.getUTCMonth() === viewMonth;
      const isToday = dateKey === todayKey;
      const isSelected = dateKey === currentSelectedDate;
      const dayEvents = byDate.get(dateKey) || [];

      const classes = [
        "calendar-day",
        isCurrentMonth ? "" : "other-month",
        isToday ? "is-today" : "",
        isSelected ? "is-selected" : "",
      ]
        .filter(Boolean)
        .join(" ");

      const visibleEvents = dayEvents.slice(0, 3);
      const extraCount = dayEvents.length - visibleEvents.length;

      const pillsHtml = visibleEvents
        .map(
          (cita) => `
        <span
          class="calendar-pill ${escapeHtml(cita.estado_cita)}"
          title="#${cita.id_cita} · ${formatTimeUtc(cita.fecha_hora_cita)} · ${escapeHtml(
            cita.motivo_cita
          )} (${ESTADO_CITA_LABELS[cita.estado_cita] || cita.estado_cita})"
        >
          ${formatTimeUtc(cita.fecha_hora_cita)} ${escapeHtml(cita.motivo_cita)}
        </span>
      `
        )
        .join("");

      cellsHtml += `
        <button
          type="button"
          class="${classes}"
          data-cal-date="${dateKey}"
          aria-label="${dateKey}, ${dayEvents.length} citas"
        >
          <span class="calendar-day-num">
            <span>${cellDate.getUTCDate()}</span>
            ${dayEvents.length > 0 ? `<span class="text-xs text-muted">${dayEvents.length}</span>` : ""}
          </span>
          <div class="calendar-events">
            ${pillsHtml}
            ${extraCount > 0 ? `<span class="text-xs text-muted">+${extraCount} más</span>` : ""}
          </div>
        </button>
      `;
    }

    container.innerHTML = `
      <div class="calendar-widget">
        <div class="calendar-header">
          <div class="flex items-center gap-2">
            <button type="button" class="btn btn-secondary btn-sm" data-cal-prev aria-label="Mes anterior">
              ${icons.chevronLeft}
            </button>
            <button type="button" class="btn btn-secondary btn-sm" data-cal-today>Hoy</button>
            <button type="button" class="btn btn-secondary btn-sm" data-cal-next aria-label="Mes siguiente">
              ${icons.chevronRight}
            </button>
          </div>
          <h3 class="calendar-title">${MONTH_NAMES[viewMonth]} ${viewYear}</h3>
          ${
            currentSelectedDate
              ? `<button type="button" class="btn btn-ghost btn-sm" data-cal-clear>Ver todas las fechas</button>`
              : `<span class="text-xs text-muted">Haz clic en un día para filtrar</span>`
          }
        </div>

        <div class="calendar-legend" aria-label="Leyenda de estados de citas">
          <span class="legend-item"><span class="legend-dot pendiente"></span>Pendiente</span>
          <span class="legend-item"><span class="legend-dot confirmada"></span>Confirmada</span>
          <span class="legend-item"><span class="legend-dot completada"></span>Completada</span>
          <span class="legend-item"><span class="legend-dot cancelada"></span>Cancelada</span>
        </div>

        <div class="calendar-weekdays">
          ${WEEKDAYS.map((d) => `<div class="calendar-weekday">${d}</div>`).join("")}
        </div>
        <div class="calendar-grid">${cellsHtml}</div>
      </div>
    `;

    container.querySelector("[data-cal-prev]")?.addEventListener("click", () => {
      viewMonth -= 1;
      if (viewMonth < 0) {
        viewMonth = 11;
        viewYear -= 1;
      }
      render();
    });

    container.querySelector("[data-cal-next]")?.addEventListener("click", () => {
      viewMonth += 1;
      if (viewMonth > 11) {
        viewMonth = 0;
        viewYear += 1;
      }
      render();
    });

    container.querySelector("[data-cal-today]")?.addEventListener("click", () => {
      const today = new Date();
      viewYear = today.getUTCFullYear();
      viewMonth = today.getUTCMonth();
      currentSelectedDate = todayUtcDateKey();
      render();
      onSelectDate?.(currentSelectedDate);
    });

    container.querySelector("[data-cal-clear]")?.addEventListener("click", () => {
      currentSelectedDate = null;
      render();
      onSelectDate?.(null);
    });

    container.querySelectorAll("[data-cal-date]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const picked = btn.getAttribute("data-cal-date");
        currentSelectedDate = currentSelectedDate === picked ? null : picked;
        render();
        onSelectDate?.(currentSelectedDate);
      });
    });
  }

  render();

  return {
    update(newAppointments, newSelectedDate = currentSelectedDate) {
      currentAppointments = newAppointments || [];
      currentSelectedDate = newSelectedDate;
      render();
    },
  };
}
