/**
 * Vista de Calendario y Citas para Clientes (RF02, RF04, RF06).
 * Incluye calendario gráfico, agendamiento con disponibilidad real en bloques de 30 min,
 * edición de citas pendientes, cancelación con motivo y flujo de reprogramación.
 */

import { authState } from "../../auth.js";
import { createCalendarComponent } from "../../components/calendar.js";
import { icons } from "../../components/icons.js";
import { openModal } from "../../components/modal.js";
import { notificationsController } from "../../components/notifications.js";
import { showToast } from "../../components/toast.js";
import { ESTADO_CITA_LABELS } from "../../config.js";
import { citaService } from "../../services/citaService.js";
import { mascotaService } from "../../services/mascotaService.js";
import { registroService } from "../../services/registroService.js";
import { usuarioService } from "../../services/usuarioService.js";
import {
  buildUtcIso,
  escapeHtml,
  formatDateTimeUtc,
  todayUtcDateKey,
  toUtcDateKey,
} from "../../utils/format.js";

/**
 * Monta un selector de disponibilidad real (/citas/disponibilidad) dentro de un contenedor.
 */
async function loadAvailabilitySlots({ vetId, fecha, slotsContainer, hiddenTimeInput, onSelect }) {
  if (!vetId || !fecha) {
    slotsContainer.innerHTML = `<p class="text-xs text-muted">Selecciona veterinario y fecha para ver horarios.</p>`;
    hiddenTimeInput.value = "";
    return;
  }

  slotsContainer.innerHTML = `<div class="flex items-center gap-2 text-xs text-muted"><span class="spinner spinner-sm"></span> Consultando horarios disponibles…</div>`;
  hiddenTimeInput.value = "";

  try {
    const res = await citaService.consultarDisponibilidad(vetId, fecha);
    const available = res.horarios_disponibles || [];
    const occupied = res.horarios_ocupados || [];
    const allSlots = [...new Set([...available, ...occupied])].sort();

    if (allSlots.length === 0) {
      slotsContainer.innerHTML = `<div class="alert alert-warning text-xs">No quedan bloques horarios disponibles para esta fecha. Selecciona otro día.</div>`;
      return;
    }

    slotsContainer.innerHTML = `
      <p class="text-xs text-muted">
        Bloques de 30 min (horario clínica UTC): <strong>${available.length} disponibles</strong>, ${occupied.length} ocupados.
      </p>
      <div class="slots-grid" role="radiogroup" aria-label="Horarios disponibles">
        ${allSlots
          .map((slot) => {
            const isOccupied = occupied.includes(slot);
            return `
              <button
                type="button"
                class="slot-btn ${isOccupied ? "occupied" : ""}"
                data-slot="${slot}"
                ${isOccupied ? "disabled title='Horario ocupado'" : ""}
              >
                ${slot}
              </button>
            `;
          })
          .join("")}
      </div>
    `;

    slotsContainer.querySelectorAll("[data-slot]:not(:disabled)").forEach((btn) => {
      btn.addEventListener("click", () => {
        slotsContainer.querySelectorAll(".slot-btn").forEach((b) => b.classList.remove("selected"));
        btn.classList.add("selected");
        const chosen = btn.getAttribute("data-slot");
        hiddenTimeInput.value = chosen;
        onSelect?.(chosen);
      });
    });
  } catch (err) {
    slotsContainer.innerHTML = `<div class="alert alert-danger text-xs">${escapeHtml(err.message)}</div>`;
  }
}

export async function renderClienteCitasView(container) {
  const user = authState.getUser();
  let citas = [];
  let mascotas = [];
  let veterinarios = [];
  let selectedDate = null;
  let statusFilter = "todas";

  const petMap = new Map();
  const vetMap = new Map();

  async function loadAll() {
    container.innerHTML = `<div class="loading-state"><div class="spinner"></div><p>Cargando agenda y citas…</p></div>`;
    try {
      const [citasRes, mascotasRes, vetsRes] = await Promise.all([
        citaService.listarPorUsuario(user.id_usuario),
        mascotaService.listar(),
        usuarioService.listarVeterinarios(),
      ]);
      citas = citasRes || [];
      mascotas = mascotasRes || [];
      veterinarios = vetsRes || [];

      petMap.clear();
      mascotas.forEach((m) => petMap.set(m.id_mascota, m));
      vetMap.clear();
      veterinarios.forEach((v) => vetMap.set(v.id_usuario, v));

      draw();
    } catch (err) {
      container.innerHTML = `<div class="alert alert-danger">${escapeHtml(err.message)}</div>`;
    }
  }

  function getPetName(id) {
    const p = petMap.get(id);
    return p ? `${p.nombre_mascota} (${p.especie_mascota})` : `Mascota #${id}`;
  }

  function getVetName(id) {
    if (!id) return "Sin asignar";
    const v = vetMap.get(id);
    return v ? `Dr(a). ${v.nombre_usuario} ${v.apellido_usuario}` : `Veterinario #${id}`;
  }

  function openScheduleModal(editCita = null) {
    if (mascotas.length === 0) {
      showToast("Primero debes registrar al menos una mascota activa.", "warning");
      return;
    }
    if (veterinarios.length === 0) {
      showToast("No hay veterinarios activos disponibles en este momento.", "warning");
      return;
    }

    const isEdit = Boolean(editCita);
    const defaultDate = editCita
      ? toUtcDateKey(editCita.fecha_hora_cita)
      : selectedDate || todayUtcDateKey();

    openModal({
      title: isEdit ? `Editar cita #${editCita.id_cita}` : "Solicitar nueva cita veterinaria",
      size: "lg",
      bodyHtml: `
        <div id="cita-modal-error" class="alert alert-danger mb-4 hidden" role="alert"></div>
        <form id="cita-form" class="form-grid" novalidate>
          <div class="form-row-2">
            <div class="form-group">
              <label class="form-label" for="cita-mascota">Mascota</label>
              <select id="cita-mascota" name="id_mascota" class="form-control" required>
                ${mascotas
                  .map(
                    (m) => `
                  <option value="${m.id_mascota}" ${
                      editCita?.id_mascota === m.id_mascota ? "selected" : ""
                    }>
                    ${escapeHtml(m.nombre_mascota)} (${escapeHtml(m.especie_mascota)})
                  </option>
                `
                  )
                  .join("")}
              </select>
            </div>
            <div class="form-group">
              <label class="form-label" for="cita-vet">Veterinario</label>
              <select id="cita-vet" name="id_veterinario" class="form-control" required>
                ${veterinarios
                  .map(
                    (v) => `
                  <option value="${v.id_usuario}" ${
                      editCita?.id_veterinario === v.id_usuario ? "selected" : ""
                    }>
                    Dr(a). ${escapeHtml(v.nombre_usuario)} ${escapeHtml(v.apellido_usuario)}
                  </option>
                `
                  )
                  .join("")}
              </select>
            </div>
          </div>

          <div class="form-group">
            <label class="form-label" for="cita-fecha">Fecha de la cita</label>
            <input
              id="cita-fecha"
              name="fecha"
              type="date"
              class="form-control"
              min="${todayUtcDateKey()}"
              value="${defaultDate}"
              required
            />
          </div>

          <div class="form-group">
            <label class="form-label">Horario disponible</label>
            <input type="hidden" id="cita-hora" name="hora" />
            <div id="cita-slots-box"></div>
          </div>

          <div class="form-group">
            <label class="form-label" for="cita-motivo">Motivo de la consulta</label>
            <input
              id="cita-motivo"
              name="motivo_cita"
              type="text"
              class="form-control"
              maxlength="100"
              placeholder="Ej. Vacunación anual, control general, revisión dermatológica"
              value="${escapeHtml(editCita?.motivo_cita || "")}"
              required
            />
          </div>

          <div class="flex justify-between gap-2 mt-2">
            <button type="button" class="btn btn-secondary" data-modal-close>Cancelar</button>
            <button type="submit" id="cita-submit-btn" class="btn btn-primary">
              ${isEdit ? "Guardar cambios" : "Solicitar cita"}
            </button>
          </div>
        </form>
      `,
      onMount(dialog, close) {
        const vetSelect = dialog.querySelector("#cita-vet");
        const dateInput = dialog.querySelector("#cita-fecha");
        const slotsBox = dialog.querySelector("#cita-slots-box");
        const horaInput = dialog.querySelector("#cita-hora");
        const errBox = dialog.querySelector("#cita-modal-error");
        const form = dialog.querySelector("#cita-form");
        const submitBtn = dialog.querySelector("#cita-submit-btn");

        const refreshSlots = () =>
          loadAvailabilitySlots({
            vetId: Number(vetSelect.value),
            fecha: dateInput.value,
            slotsContainer: slotsBox,
            hiddenTimeInput: horaInput,
          });

        vetSelect.addEventListener("change", refreshSlots);
        dateInput.addEventListener("change", refreshSlots);
        refreshSlots();

        form.addEventListener("submit", async (e) => {
          e.preventDefault();
          errBox.classList.add("hidden");

          const fd = new FormData(form);
          const id_mascota = Number(fd.get("id_mascota"));
          const id_veterinario = Number(fd.get("id_veterinario"));
          const fecha = String(fd.get("fecha") || "");
          const hora = String(fd.get("hora") || "");
          const motivo_cita = String(fd.get("motivo_cita") || "").trim();

          if (!hora) {
            errBox.textContent = "Selecciona un bloque horario disponible antes de continuar.";
            errBox.classList.remove("hidden");
            return;
          }
          if (!motivo_cita) {
            errBox.textContent = "Indica el motivo de la consulta.";
            errBox.classList.remove("hidden");
            return;
          }

          const payload = {
            id_mascota,
            id_veterinario,
            fecha_hora_cita: buildUtcIso(fecha, hora),
            motivo_cita,
          };

          submitBtn.disabled = true;
          try {
            if (isEdit) {
              await citaService.actualizar(editCita.id_cita, payload);
              showToast(`Cita #${editCita.id_cita} actualizada.`, "success");
            } else {
              await citaService.crear(payload);
              showToast("Cita solicitada correctamente. Queda pendiente de confirmación.", "success");
            }
            close();
            await loadAll();
            notificationsController.refresh();
          } catch (err) {
            errBox.textContent = err.message;
            errBox.classList.remove("hidden");
          } finally {
            submitBtn.disabled = false;
          }
        });
      },
    });
  }

  function openCancelOrRescheduleModal(cita, mode) {
    const isCancel = mode === "cancel";
    openModal({
      title: isCancel
        ? `Cancelar cita #${cita.id_cita}`
        : `Proponer reprogramación — Cita #${cita.id_cita}`,
      size: "lg",
      bodyHtml: `
        <div id="action-modal-error" class="alert alert-danger mb-4 hidden" role="alert"></div>
        <form id="action-cita-form" class="form-grid" novalidate>
          <div class="form-group">
            <label class="form-label" for="action-motivo">
              ${isCancel ? "Motivo de cancelación (obligatorio)" : "Motivo del cambio (opcional)"}
            </label>
            <textarea
              id="action-motivo"
              name="motivo_cancelacion"
              rows="2"
              class="form-control"
              maxlength="255"
              placeholder="Describe brevemente el motivo (mín. 3 caracteres)"
              ${isCancel ? "required" : ""}
            ></textarea>
          </div>

          ${
            isCancel
              ? `<label class="flex items-center gap-2 text-sm font-semibold">
                   <input type="checkbox" id="toggle-propose-date" />
                   Proponer una nueva fecha alternativa al veterinario
                 </label>`
              : ""
          }

          <div id="propose-date-section" class="form-grid ${isCancel ? "hidden" : ""}">
            <div class="form-group">
              <label class="form-label" for="prop-fecha">Nueva fecha propuesta</label>
              <input
                id="prop-fecha"
                type="date"
                class="form-control"
                min="${todayUtcDateKey()}"
                value="${todayUtcDateKey()}"
              />
            </div>
            <div class="form-group">
              <label class="form-label">Horario disponible con ${escapeHtml(getVetName(cita.id_veterinario))}</label>
              <input type="hidden" id="prop-hora" />
              <div id="prop-slots-box"></div>
            </div>
          </div>

          <div class="flex justify-between gap-2 mt-2">
            <button type="button" class="btn btn-secondary" data-modal-close>Volver</button>
            <button type="submit" id="action-submit-btn" class="btn ${isCancel ? "btn-danger" : "btn-warning"}">
              ${isCancel ? "Confirmar cancelación" : "Enviar propuesta"}
            </button>
          </div>
        </form>
      `,
      onMount(dialog, close) {
        const form = dialog.querySelector("#action-cita-form");
        const errBox = dialog.querySelector("#action-modal-error");
        const toggle = dialog.querySelector("#toggle-propose-date");
        const proposeSection = dialog.querySelector("#propose-date-section");
        const fechaInput = dialog.querySelector("#prop-fecha");
        const horaInput = dialog.querySelector("#prop-hora");
        const slotsBox = dialog.querySelector("#prop-slots-box");
        const submitBtn = dialog.querySelector("#action-submit-btn");

        const refreshSlots = () => {
          if (!cita.id_veterinario) {
            slotsBox.innerHTML = `<input type="time" id="manual-prop-time" class="form-control" />`;
            return;
          }
          loadAvailabilitySlots({
            vetId: cita.id_veterinario,
            fecha: fechaInput.value,
            slotsContainer: slotsBox,
            hiddenTimeInput: horaInput,
          });
        };

        if (!isCancel) {
          refreshSlots();
        }

        toggle?.addEventListener("change", () => {
          proposeSection.classList.toggle("hidden", !toggle.checked);
          if (toggle.checked) refreshSlots();
        });

        fechaInput?.addEventListener("change", refreshSlots);

        form.addEventListener("submit", async (e) => {
          e.preventDefault();
          errBox.classList.add("hidden");

          const motivo = String(dialog.querySelector("#action-motivo")?.value || "").trim();
          const wantsDate = !isCancel || Boolean(toggle?.checked);
          const selectedTime =
            horaInput.value || dialog.querySelector("#manual-prop-time")?.value || "";

          if (isCancel && motivo.length < 3) {
            errBox.textContent = "El motivo de cancelación debe tener al menos 3 caracteres.";
            errBox.classList.remove("hidden");
            return;
          }
          if (!isCancel && motivo && motivo.length < 3) {
            errBox.textContent = "Si incluyes un motivo, debe tener al menos 3 caracteres.";
            errBox.classList.remove("hidden");
            return;
          }
          if (wantsDate && !selectedTime) {
            errBox.textContent = "Selecciona un bloque horario para la fecha propuesta.";
            errBox.classList.remove("hidden");
            return;
          }

          submitBtn.disabled = true;
          try {
            if (isCancel) {
              const payload = { motivo_cancelacion: motivo };
              if (wantsDate) {
                payload.fecha_propuesta = buildUtcIso(fechaInput.value, selectedTime);
              }
              await citaService.cancelar(cita.id_cita, payload);
              showToast(`Cita #${cita.id_cita} cancelada.`, "info");
            } else {
              const payload = {
                fecha_propuesta: buildUtcIso(fechaInput.value, selectedTime),
              };
              if (motivo) payload.motivo_cancelacion = motivo;
              await citaService.proponerReprogramacion(cita.id_cita, payload);
              showToast(`Se envió la propuesta de reprogramación para la cita #${cita.id_cita}.`, "success");
            }
            close();
            await loadAll();
            notificationsController.refresh();
          } catch (err) {
            errBox.textContent = err.message;
            errBox.classList.remove("hidden");
          } finally {
            submitBtn.disabled = false;
          }
        });
      },
    });
  }

  async function openMedicalRecordModal(citaId) {
    try {
      const reg = await registroService.obtenerPorCita(citaId);
      openModal({
        title: `Registro médico — Cita #${citaId}`,
        bodyHtml: `
          <div class="metrics-row" style="margin-top: 0;">
            <div class="metric-pill"><span class="text-muted">Peso</span><strong>${reg.peso_mascota} kg</strong></div>
            <div class="metric-pill"><span class="text-muted">Temperatura</span><strong>${
              reg.temperatura_mascota != null ? `${reg.temperatura_mascota} °C` : "No registrada"
            }</strong></div>
            <div class="metric-pill"><span class="text-muted">Frec. cardíaca</span><strong>${
              reg.frecuencia_cardiaca != null ? `${reg.frecuencia_cardiaca} lpm` : "No registrada"
            }</strong></div>
          </div>
          <div class="form-grid mt-3">
            <div><span class="text-xs text-muted font-bold">SÍNTOMAS</span><p class="text-sm">${escapeHtml(reg.sintomas_mascota)}</p></div>
            <div><span class="text-xs text-muted font-bold">DIAGNÓSTICO</span><p class="text-sm">${escapeHtml(reg.diagnostico_mascota)}</p></div>
            <div><span class="text-xs text-muted font-bold">TRATAMIENTO</span><p class="text-sm">${escapeHtml(reg.tratamiento_mascota)}</p></div>
            <p class="text-xs text-muted">Registrado el ${escapeHtml(formatDateTimeUtc(reg.fecha_registro))}</p>
          </div>
        `,
      });
    } catch (err) {
      showToast(err.message, "error");
    }
  }

  function renderAppointmentsList() {
    const listRoot = document.getElementById("cliente-citas-list");
    if (!listRoot) return;

    const filtered = citas.filter((c) => {
      const matchDate = !selectedDate || toUtcDateKey(c.fecha_hora_cita) === selectedDate;
      const matchStatus = statusFilter === "todas" || c.estado_cita === statusFilter;
      return matchDate && matchStatus;
    });

    if (filtered.length === 0) {
      listRoot.innerHTML = `
        <div class="empty-state">
          ${icons.calendar}
          <h3>No hay citas para el filtro seleccionado</h3>
          <p class="text-sm">Prueba limpiando la fecha o solicita una nueva cita veterinaria.</p>
        </div>
      `;
      return;
    }

    listRoot.innerHTML = filtered
      .map((c) => {
        const canAcceptProposal =
          Boolean(c.fecha_propuesta) &&
          c.estado_cita !== "completada" &&
          c.propuesta_por_id !== user.id_usuario;

        const isOwnProposal =
          Boolean(c.fecha_propuesta) &&
          c.estado_cita !== "completada" &&
          c.propuesta_por_id === user.id_usuario;

        return `
          <article class="appointment-item">
            <div class="flex justify-between items-center flex-wrap gap-2">
              <div class="flex items-center gap-2 flex-wrap">
                <strong>Cita #${c.id_cita}</strong>
                <span class="badge badge-${escapeHtml(c.estado_cita)}">
                  ${escapeHtml(ESTADO_CITA_LABELS[c.estado_cita] || c.estado_cita)}
                </span>
              </div>
              <span class="text-sm font-semibold">${escapeHtml(formatDateTimeUtc(c.fecha_hora_cita))}</span>
            </div>

            <p class="text-sm"><strong>Motivo:</strong> ${escapeHtml(c.motivo_cita)}</p>
            <div class="flex flex-wrap gap-4 text-xs text-muted">
              <span><strong>Mascota:</strong> ${escapeHtml(getPetName(c.id_mascota))}</span>
              <span><strong>Veterinario:</strong> ${escapeHtml(getVetName(c.id_veterinario))}</span>
            </div>

            ${
              c.motivo_cancelacion
                ? `<p class="text-xs text-muted"><strong>Nota / Motivo:</strong> ${escapeHtml(
                    c.motivo_cancelacion
                  )}</p>`
                : ""
            }

            ${
              c.fecha_propuesta && c.estado_cita !== "completada"
                ? `<div class="proposal-box">
                     <strong>Fecha propuesta para reprogramación:</strong>
                     ${escapeHtml(formatDateTimeUtc(c.fecha_propuesta))}
                     ${
                       isOwnProposal
                         ? `<div class="mt-2">Esperando respuesta del veterinario.</div>`
                         : ""
                     }
                   </div>`
                : ""
            }

            <div class="flex flex-wrap gap-2 mt-2">
              ${
                canAcceptProposal
                  ? `<button type="button" class="btn btn-success btn-sm" data-accept-reprog="${c.id_cita}">
                       ${icons.check} Aceptar reprogramación
                     </button>`
                  : ""
              }
              ${
                c.estado_cita === "pendiente"
                  ? `<button type="button" class="btn btn-secondary btn-sm" data-edit-cita="${c.id_cita}">
                       Editar
                     </button>`
                  : ""
              }
              ${
                c.estado_cita === "pendiente" || c.estado_cita === "confirmada"
                  ? `<button type="button" class="btn btn-warning btn-sm" data-reprog-cita="${c.id_cita}">
                       Proponer fecha
                     </button>
                     <button type="button" class="btn btn-danger btn-sm" data-cancel-cita="${c.id_cita}">
                       Cancelar
                     </button>`
                  : ""
              }
              ${
                c.estado_cita === "completada"
                  ? `<button type="button" class="btn btn-secondary btn-sm" data-view-record="${c.id_cita}">
                       ${icons.clipboard} Ver registro médico
                     </button>`
                  : ""
              }
            </div>
          </article>
        `;
      })
      .join("");

    listRoot.querySelectorAll("[data-edit-cita]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const cita = citas.find((x) => x.id_cita === Number(btn.dataset.editCita));
        if (cita) openScheduleModal(cita);
      });
    });

    listRoot.querySelectorAll("[data-cancel-cita]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const cita = citas.find((x) => x.id_cita === Number(btn.dataset.cancelCita));
        if (cita) openCancelOrRescheduleModal(cita, "cancel");
      });
    });

    listRoot.querySelectorAll("[data-reprog-cita]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const cita = citas.find((x) => x.id_cita === Number(btn.dataset.reprogCita));
        if (cita) openCancelOrRescheduleModal(cita, "reprogram");
      });
    });

    listRoot.querySelectorAll("[data-accept-reprog]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const id = Number(btn.dataset.acceptReprog);
        try {
          await citaService.aceptarReprogramacion(id);
          showToast(`Reprogramación aceptada. Cita #${id} confirmada.`, "success");
          await loadAll();
          notificationsController.refresh();
        } catch (err) {
          showToast(err.message, "error");
        }
      });
    });

    listRoot.querySelectorAll("[data-view-record]").forEach((btn) => {
      btn.addEventListener("click", () => {
        openMedicalRecordModal(Number(btn.dataset.viewRecord));
      });
    });
  }

  function draw() {
    container.innerHTML = `
      <div class="page-header">
        <div>
          <h2>Calendario y Mis Citas</h2>
          <p>Consulta tu agenda veterinaria, solicita horarios disponibles o gestiona reprogramaciones.</p>
        </div>
        <button type="button" class="btn btn-primary" id="btn-new-cita">
          ${icons.plus} Solicitar cita
        </button>
      </div>

      <div class="grid-sidebar-split">
        <section>
          <div id="cliente-calendar-mount"></div>
        </section>

        <section class="card">
          <div class="card-header">
            <div>
              <h3>Listado de citas</h3>
              <span class="text-xs text-muted" id="citas-filter-label">
                ${selectedDate ? `Fecha seleccionada: ${selectedDate}` : "Mostrando todas las fechas"}
              </span>
            </div>
            <select id="citas-status-filter" class="form-control" style="width: auto;" aria-label="Filtrar por estado">
              <option value="todas" ${statusFilter === "todas" ? "selected" : ""}>Todos los estados</option>
              <option value="pendiente" ${statusFilter === "pendiente" ? "selected" : ""}>Pendientes</option>
              <option value="confirmada" ${statusFilter === "confirmada" ? "selected" : ""}>Confirmadas</option>
              <option value="completada" ${statusFilter === "completada" ? "selected" : ""}>Completadas</option>
              <option value="cancelada" ${statusFilter === "cancelada" ? "selected" : ""}>Canceladas</option>
            </select>
          </div>
          <div class="card-body form-grid" id="cliente-citas-list"></div>
        </section>
      </div>
    `;

    document.getElementById("btn-new-cita")?.addEventListener("click", () => openScheduleModal());

    document.getElementById("citas-status-filter")?.addEventListener("change", (e) => {
      statusFilter = e.target.value;
      renderAppointmentsList();
    });

    createCalendarComponent(document.getElementById("cliente-calendar-mount"), {
      appointments: citas,
      selectedDate,
      onSelectDate(dateKey) {
        selectedDate = dateKey;
        const label = document.getElementById("citas-filter-label");
        if (label) {
          label.textContent = selectedDate
            ? `Fecha seleccionada: ${selectedDate}`
            : "Mostrando todas las fechas";
        }
        renderAppointmentsList();
      },
    });

    renderAppointmentsList();
  }

  await loadAll();
}
