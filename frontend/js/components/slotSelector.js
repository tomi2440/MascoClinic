/**
 * Selector reutilizable de bloques horarios reales (/citas/disponibilidad).
 * Incluye token por contenedor para descartar respuestas obsoletas ante cambios rápidos
 * y soporte para conservar el horario actual al editar citas pendientes.
 */

import { citaService } from "../services/citaService.js";
import { escapeHtml } from "../utils/format.js";

const containerRequestSeq = new WeakMap();

/**
 * Carga y renderiza los bloques horarios de un veterinario en una fecha dada.
 * @param {object} options
 * @param {number|null} options.vetId
 * @param {string} options.fecha Fecha YYYY-MM-DD
 * @param {HTMLElement} options.slotsContainer
 * @param {HTMLInputElement} options.hiddenTimeInput
 * @param {Function} [options.onSelect]
 * @param {boolean} [options.showSummary=true]
 * @param {{ time: string, label?: string } | null} [options.preserveSlot=null]
 */
export async function loadAvailabilitySlots({
  vetId,
  fecha,
  slotsContainer,
  hiddenTimeInput,
  onSelect,
  showSummary = true,
  preserveSlot = null,
}) {
  if (!slotsContainer || !hiddenTimeInput) return;

  const seq = (containerRequestSeq.get(slotsContainer) || 0) + 1;
  containerRequestSeq.set(slotsContainer, seq);

  if (!vetId || !fecha) {
    slotsContainer.innerHTML = `<p class="text-xs text-muted">Selecciona veterinario y fecha para ver horarios.</p>`;
    hiddenTimeInput.value = "";
    return;
  }

  const preservedTime = preserveSlot?.time || "";
  const preservedLabel = preserveSlot?.label || "actual";

  slotsContainer.innerHTML = `<div class="flex items-center gap-2 text-xs text-muted"><span class="spinner spinner-sm"></span> Consultando horarios disponibles…</div>`;
  hiddenTimeInput.value = preservedTime;

  try {
    const res = await citaService.consultarDisponibilidad(vetId, fecha);
    if (containerRequestSeq.get(slotsContainer) !== seq || !slotsContainer.isConnected) {
      return;
    }

    const available = res.horarios_disponibles || [];
    const occupied = res.horarios_ocupados || [];
    const allSlots = [
      ...new Set([...available, ...occupied, ...(preservedTime ? [preservedTime] : [])]),
    ].sort();

    if (allSlots.length === 0) {
      slotsContainer.innerHTML = `<div class="alert alert-warning text-xs">No quedan bloques horarios disponibles para esta fecha. Selecciona otro día.</div>`;
      hiddenTimeInput.value = "";
      return;
    }

    const occupiedCount = preservedTime
      ? occupied.filter((slot) => slot !== preservedTime).length
      : occupied.length;
    const availableCount = available.length + (preservedTime && !available.includes(preservedTime) ? 1 : 0);

    const summaryHtml = showSummary
      ? `<p class="text-xs text-muted">
           Bloques de 30 min (horario clínica UTC): <strong>${availableCount} disponibles</strong>, ${occupiedCount} ocupados.${
             preservedTime
               ? ` Se mantiene preseleccionado tu horario actual (<strong>${escapeHtml(
                   preservedTime
                 )}</strong>).`
               : ""
           }
         </p>`
      : "";

    slotsContainer.innerHTML = `
      ${summaryHtml}
      <div class="slots-grid" role="radiogroup" aria-label="Horarios disponibles">
        ${allSlots
          .map((slot) => {
            const isPreserved = Boolean(preservedTime && slot === preservedTime);
            const isOccupied = !isPreserved && occupied.includes(slot);
            const isSelected = isPreserved;
            return `
              <button
                type="button"
                class="slot-btn ${isOccupied ? "occupied" : ""} ${isSelected ? "selected" : ""}"
                data-slot="${escapeHtml(slot)}"
                aria-checked="${isSelected ? "true" : "false"}"
                role="radio"
                ${
                  isOccupied
                    ? "disabled title='Horario ocupado'"
                    : isPreserved
                    ? `title="Horario actual de la cita"`
                    : ""
                }
              >
                ${escapeHtml(slot)}${isPreserved ? ` (${escapeHtml(preservedLabel)})` : ""}
              </button>
            `;
          })
          .join("")}
      </div>
    `;

    if (preservedTime) {
      hiddenTimeInput.value = preservedTime;
    }

    slotsContainer.querySelectorAll("[data-slot]:not(:disabled)").forEach((btn) => {
      btn.addEventListener("click", () => {
        slotsContainer.querySelectorAll(".slot-btn").forEach((b) => {
          b.classList.remove("selected");
          b.setAttribute("aria-checked", "false");
        });
        btn.classList.add("selected");
        btn.setAttribute("aria-checked", "true");
        const chosen = btn.getAttribute("data-slot");
        hiddenTimeInput.value = chosen;
        onSelect?.(chosen);
      });
    });
  } catch (err) {
    if (containerRequestSeq.get(slotsContainer) !== seq || !slotsContainer.isConnected) {
      return;
    }
    slotsContainer.innerHTML = `<div class="alert alert-danger text-xs">${escapeHtml(err.message)}</div>`;
  }
}
