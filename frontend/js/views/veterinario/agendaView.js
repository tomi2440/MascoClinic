/**
 * Vista de Agenda y Calendario para Veterinarios y Administradores (RF02, RF06).
 * Incluye pendientes por confirmar, citas del día, calendario gráfico interactivo,
 * gestión de confirmaciones/cancelaciones/reprogramaciones y registro médico directo.
 */

import { authState } from "../../auth.js";
import { createCalendarComponent } from "../../components/calendar.js";
import { icons } from "../../components/icons.js";
import { openModal } from "../../components/modal.js";
import { notificationsController } from "../../components/notifications.js";
import { loadAvailabilitySlots } from "../../components/slotSelector.js";
import { showToast } from "../../components/toast.js";
import { ESTADO_CITA_LABELS, ROLES } from "../../config.js";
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

export async function renderVeterinarioAgendaView(container) {
  const user = authState.getUser();
  const isAdmin = user.role_id === ROLES.ADMIN;

  let activeTab = "calendario";
  let allCitas = [];
  let pendingCitas = [];
  let dayCitas = [];
  let veterinarios = [];
  let selectedAdminVetId = "todos";
  let selectedCalendarDate = null;
  let dayTabDate = todayUtcDateKey();
  let statusFilter = "todas";
  const petCache = new Map();
  const vetCache = new Map();

  async function hydratePets(citasList) {
    const missingIds = [
      ...new Set(
        citasList
          .map((c) => c.id_mascota)
          .filter((id) => id && !petCache.has(id))
      ),
    ];
    if (missingIds.length === 0) return;

    const results = await Promise.allSettled(
      missingIds.map((id) => mascotaService.obtenerPorId(id))
    );
    results.forEach((res) => {
      if (res.status === "fulfilled" && res.value) {
        petCache.set(res.value.id_mascota, res.value);
      }
    });
  }

  async function loadAll() {
    container.innerHTML = `<div class="loading-state"><div class="spinner"></div><p>Cargando agenda veterinaria…</p></div>`;
    try {
      const [pendingRes, dayRes, vetsRes] = await Promise.all([
        citaService.listarPendientes(),
        citaService.listarPorDia(dayTabDate),
        usuarioService.listarVeterinarios(),
      ]);

      const rawPending = pendingRes || [];
      const rawDay = dayRes || [];
      veterinarios = vetsRes || [];
      vetCache.clear();
      veterinarios.forEach((v) => vetCache.set(v.id_usuario, v));

      if (isAdmin && selectedAdminVetId !== "todos") {
        const selectedVetNum = Number(selectedAdminVetId);
        pendingCitas = rawPending.filter((c) => c.id_veterinario === selectedVetNum);
        dayCitas = rawDay.filter((c) => c.id_veterinario === selectedVetNum);
      } else {
        pendingCitas = rawPending;
        dayCitas = rawDay;
      }

      if (isAdmin) {
        if (selectedAdminVetId !== "todos") {
          allCitas = (await citaService.listarPorVeterinario(Number(selectedAdminVetId))) || [];
        } else {
          const settled = await Promise.allSettled(
            veterinarios.map((v) => citaService.listarPorVeterinario(v.id_usuario))
          );
          const merged = new Map();
          settled.forEach((r) => {
            if (r.status === "fulfilled" && Array.isArray(r.value)) {
              r.value.forEach((c) => merged.set(c.id_cita, c));
            }
          });
          pendingCitas.forEach((c) => merged.set(c.id_cita, c));
          dayCitas.forEach((c) => merged.set(c.id_cita, c));
          allCitas = [...merged.values()].sort(
            (a, b) => new Date(a.fecha_hora_cita) - new Date(b.fecha_hora_cita)
          );
        }
      } else {
        allCitas = (await citaService.listarPorVeterinario(user.id_usuario)) || [];
      }

      await hydratePets([...allCitas, ...pendingCitas, ...dayCitas]);
      draw();
    } catch (err) {
      container.innerHTML = `<div class="alert alert-danger">${escapeHtml(err.message)}</div>`;
    }
  }

  function getPetLabel(idMascota) {
    const pet = petCache.get(idMascota);
    return pet
      ? `${pet.nombre_mascota} (${pet.especie_mascota} · ${pet.raza_mascota})`
      : `Mascota #${idMascota}`;
  }

  function getVetLabel(idVet) {
    if (!idVet) return "Sin asignar";
    const vet = vetCache.get(idVet);
    return vet ? `Dr(a). ${vet.nombre_usuario} ${vet.apellido_usuario}` : `Vet #${idVet}`;
  }

  function openMedicalRecordCreateModal(cita) {
    openModal({
      title: `Registrar consulta médica — Cita #${cita.id_cita}`,
      size: "lg",
      bodyHtml: `
        <div class="alert alert-info mb-4 text-xs">
          Al guardar este registro biométrico, la cita #${cita.id_cita} (${escapeHtml(
        getPetLabel(cita.id_mascota)
      )}) pasará automáticamente a estado <strong>Completada</strong>.
        </div>
        <div id="reg-modal-error" class="alert alert-danger mb-4 hidden" role="alert"></div>
        <form id="vet-reg-form" class="form-grid" novalidate>
          <div class="form-row-2">
            <div class="form-group">
              <label class="form-label" for="reg-peso">Peso (kg) *</label>
              <input id="reg-peso" name="peso_mascota" type="number" step="0.1" min="0.1" class="form-control" required />
            </div>
            <div class="form-group">
              <label class="form-label" for="reg-temp">Temperatura (°C, 30–45)</label>
              <input id="reg-temp" name="temperatura_mascota" type="number" step="0.1" min="30" max="45" class="form-control" placeholder="Ej. 38.5" />
            </div>
          </div>
          <div class="form-group">
            <label class="form-label" for="reg-fc">Frecuencia cardíaca (lpm)</label>
            <input id="reg-fc" name="frecuencia_cardiaca" type="number" min="1" class="form-control" placeholder="Ej. 95" />
          </div>
          <div class="form-group">
            <label class="form-label" for="reg-sintomas">Síntomas observados *</label>
            <textarea id="reg-sintomas" name="sintomas_mascota" rows="2" maxlength="255" class="form-control" required></textarea>
          </div>
          <div class="form-group">
            <label class="form-label" for="reg-diagnostico">Diagnóstico *</label>
            <textarea id="reg-diagnostico" name="diagnostico_mascota" rows="2" maxlength="255" class="form-control" required></textarea>
          </div>
          <div class="form-group">
            <label class="form-label" for="reg-tratamiento">Tratamiento indicado *</label>
            <textarea id="reg-tratamiento" name="tratamiento_mascota" rows="2" maxlength="255" class="form-control" required></textarea>
          </div>
          <div class="flex justify-between gap-2 mt-2">
            <button type="button" class="btn btn-secondary" data-modal-close>Cancelar</button>
            <button type="submit" id="vet-reg-submit" class="btn btn-primary">Guardar registro y completar cita</button>
          </div>
        </form>
      `,
      onMount(dialog, close) {
        const form = dialog.querySelector("#vet-reg-form");
        const errBox = dialog.querySelector("#reg-modal-error");
        const submitBtn = dialog.querySelector("#vet-reg-submit");

        form.addEventListener("submit", async (e) => {
          e.preventDefault();
          errBox.classList.add("hidden");

          const fd = new FormData(form);
          const idCita = Number(cita.id_cita);
          const pesoRaw = String(fd.get("peso_mascota") ?? "").trim();
          const peso = Number(pesoRaw);
          const tempRaw = String(fd.get("temperatura_mascota") || "").trim();
          const fcRaw = String(fd.get("frecuencia_cardiaca") || "").trim();
          const sintomas = String(fd.get("sintomas_mascota") || "").trim();
          const diagnostico = String(fd.get("diagnostico_mascota") || "").trim();
          const tratamiento = String(fd.get("tratamiento_mascota") || "").trim();

          if (!Number.isInteger(idCita) || idCita <= 0) {
            errBox.textContent = "El identificador de la cita no es válido.";
            errBox.classList.remove("hidden");
            return;
          }
          if (pesoRaw === "" || !Number.isFinite(peso) || peso <= 0) {
            errBox.textContent = "El peso debe ser mayor a 0 kg.";
            errBox.classList.remove("hidden");
            return;
          }
          let temperatura = null;
          if (tempRaw !== "") {
            temperatura = Number(tempRaw);
            if (!Number.isFinite(temperatura) || temperatura < 30 || temperatura > 45) {
              errBox.textContent = "La temperatura debe estar entre 30 y 45 °C.";
              errBox.classList.remove("hidden");
              return;
            }
          }
          let frecuenciaCardiaca = null;
          if (fcRaw !== "") {
            frecuenciaCardiaca = Number(fcRaw);
            if (!Number.isInteger(frecuenciaCardiaca) || frecuenciaCardiaca <= 0) {
              errBox.textContent = "La frecuencia cardíaca debe ser un número entero mayor a 0.";
              errBox.classList.remove("hidden");
              return;
            }
          }
          if (!sintomas || !diagnostico || !tratamiento) {
            errBox.textContent = "Síntomas, diagnóstico y tratamiento son obligatorios.";
            errBox.classList.remove("hidden");
            return;
          }

          const payload = {
            id_cita: idCita,
            peso_mascota: peso,
            temperatura_mascota: temperatura,
            frecuencia_cardiaca: frecuenciaCardiaca,
            sintomas_mascota: sintomas,
            diagnostico_mascota: diagnostico,
            tratamiento_mascota: tratamiento,
          };

          submitBtn.disabled = true;
          try {
            await registroService.crear(payload);
            showToast(`Registro médico guardado. Cita #${cita.id_cita} completada.`, "success");
            close();
            await loadAll();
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

  function openActionModal(cita, mode) {
    const isCancel = mode === "cancel";
    openModal({
      title: isCancel
        ? `Cancelar / Rechazar cita #${cita.id_cita}`
        : `Proponer nueva fecha — Cita #${cita.id_cita}`,
      size: "lg",
      bodyHtml: `
        <div id="vet-action-err" class="alert alert-danger mb-4 hidden" role="alert"></div>
        <form id="vet-action-form" class="form-grid" novalidate>
          <div class="form-group">
            <label class="form-label" for="vet-action-motivo">
              ${isCancel ? "Motivo de cancelación / rechazo *" : "Motivo de la reprogramación (opcional)"}
            </label>
            <textarea
              id="vet-action-motivo"
              rows="2"
              maxlength="255"
              class="form-control"
              placeholder="Ej. Emergencia quirúrgica en ese horario"
              ${isCancel ? "required" : ""}
            ></textarea>
          </div>

          ${
            isCancel
              ? `<label class="flex items-center gap-2 text-sm font-semibold">
                   <input type="checkbox" id="vet-toggle-date" />
                   Proponer fecha alternativa al cliente
                 </label>`
              : ""
          }

          <div id="vet-date-section" class="form-grid ${isCancel ? "hidden" : ""}">
            <div class="form-group">
              <label class="form-label" for="vet-prop-fecha">Fecha propuesta</label>
              <input
                id="vet-prop-fecha"
                type="date"
                class="form-control"
                min="${todayUtcDateKey()}"
                value="${todayUtcDateKey()}"
              />
            </div>
            <div class="form-group">
              <label class="form-label">Horario disponible</label>
              <input type="hidden" id="vet-prop-hora" />
              <div id="vet-prop-slots"></div>
            </div>
          </div>

          <div class="flex justify-between gap-2 mt-2">
            <button type="button" class="btn btn-secondary" data-modal-close>Cerrar</button>
            <button type="submit" id="vet-action-submit" class="btn ${isCancel ? "btn-danger" : "btn-warning"}">
              ${isCancel ? "Confirmar cancelación" : "Enviar nueva fecha"}
            </button>
          </div>
        </form>
      `,
      onMount(dialog, close) {
        const form = dialog.querySelector("#vet-action-form");
        const errBox = dialog.querySelector("#vet-action-err");
        const toggle = dialog.querySelector("#vet-toggle-date");
        const dateSection = dialog.querySelector("#vet-date-section");
        const fechaInput = dialog.querySelector("#vet-prop-fecha");
        const horaInput = dialog.querySelector("#vet-prop-hora");
        const slotsBox = dialog.querySelector("#vet-prop-slots");
        const submitBtn = dialog.querySelector("#vet-action-submit");

        const effectiveVetId = cita.id_veterinario || (!isAdmin ? user.id_usuario : null);

        const refreshSlots = () => {
          if (!effectiveVetId) {
            horaInput.value = "";
            slotsBox.innerHTML = `
              <p class="text-xs text-muted mb-2">
                Esta cita no tiene un veterinario asignado; ingresa manualmente la hora propuesta (UTC).
              </p>
              <input type="time" id="vet-manual-prop-time" class="form-control" />
            `;
            return;
          }
          loadAvailabilitySlots({
            vetId: effectiveVetId,
            fecha: fechaInput.value,
            slotsContainer: slotsBox,
            hiddenTimeInput: horaInput,
            showSummary: false,
          });
        };

        if (!isCancel) refreshSlots();

        toggle?.addEventListener("change", () => {
          dateSection.classList.toggle("hidden", !toggle.checked);
          if (toggle.checked) refreshSlots();
        });
        fechaInput?.addEventListener("change", refreshSlots);

        form.addEventListener("submit", async (e) => {
          e.preventDefault();
          errBox.classList.add("hidden");

          const motivo = String(dialog.querySelector("#vet-action-motivo")?.value || "").trim();
          const wantsDate = !isCancel || Boolean(toggle?.checked);
          const time = horaInput.value || dialog.querySelector("#vet-manual-prop-time")?.value || "";

          if (isCancel && motivo.length < 3) {
            errBox.textContent = "El motivo debe tener al menos 3 caracteres.";
            errBox.classList.remove("hidden");
            return;
          }
          if (!isCancel && motivo && motivo.length < 3) {
            errBox.textContent = "Si incluyes un motivo, debe tener al menos 3 caracteres.";
            errBox.classList.remove("hidden");
            return;
          }
          if (wantsDate && !time) {
            errBox.textContent = "Selecciona un bloque horario disponible.";
            errBox.classList.remove("hidden");
            return;
          }

          submitBtn.disabled = true;
          try {
            if (isCancel) {
              const payload = { motivo_cancelacion: motivo };
              if (wantsDate) payload.fecha_propuesta = buildUtcIso(fechaInput.value, time);
              await citaService.cancelar(cita.id_cita, payload);
              showToast(`Cita #${cita.id_cita} cancelada.`, "info");
            } else {
              const payload = { fecha_propuesta: buildUtcIso(fechaInput.value, time) };
              if (motivo) payload.motivo_cancelacion = motivo;
              await citaService.proponerReprogramacion(cita.id_cita, payload);
              showToast(`Propuesta enviada al cliente para la cita #${cita.id_cita}.`, "success");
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

  function renderCitaCard(c) {
    const canAccept =
      Boolean(c.fecha_propuesta) &&
      c.estado_cita !== "completada" &&
      (isAdmin || c.propuesta_por_id !== user.id_usuario);

    const waitingClient =
      Boolean(c.fecha_propuesta) &&
      c.estado_cita !== "completada" &&
      !isAdmin &&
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
          <span><strong>Paciente:</strong> ${escapeHtml(getPetLabel(c.id_mascota))}</span>
          <span><strong>Cliente ID:</strong> #${c.id_usuario}</span>
          ${isAdmin ? `<span><strong>Veterinario:</strong> ${escapeHtml(getVetLabel(c.id_veterinario))}</span>` : ""}
        </div>

        ${
          c.motivo_cancelacion
            ? `<p class="text-xs text-muted"><strong>Observación:</strong> ${escapeHtml(c.motivo_cancelacion)}</p>`
            : ""
        }

        ${
          c.fecha_propuesta && c.estado_cita !== "completada"
            ? `<div class="proposal-box">
                 <strong>Propuesta de reprogramación:</strong> ${escapeHtml(formatDateTimeUtc(c.fecha_propuesta))}
                 ${waitingClient ? `<div class="mt-2">Esperando aceptación del cliente.</div>` : ""}
               </div>`
            : ""
        }

        <div class="flex flex-wrap gap-2 mt-2">
          ${
            c.estado_cita === "pendiente"
              ? `<button type="button" class="btn btn-success btn-sm" data-confirm-cita="${c.id_cita}">
                   ${icons.check} Confirmar
                 </button>`
              : ""
          }
          ${
            c.estado_cita === "confirmada"
              ? `<button type="button" class="btn btn-primary btn-sm" data-record-cita="${c.id_cita}">
                   ${icons.heart} Registrar consulta
                 </button>`
              : ""
          }
          ${
            canAccept
              ? `<button type="button" class="btn btn-success btn-sm" data-accept-cita="${c.id_cita}">
                   Aceptar reprogramación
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
          <a
            href="#/veterinario/pacientes?mascota=${c.id_mascota}"
            class="btn btn-ghost btn-sm"
          >
            Ver paciente
          </a>
        </div>
      </article>
    `;
  }

  function bindCitaCardEvents(root, sourceList) {
    root.querySelectorAll("[data-confirm-cita]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const id = Number(btn.dataset.confirmCita);
        btn.disabled = true;
        try {
          await citaService.confirmar(id);
          showToast(`Cita #${id} confirmada correctamente.`, "success");
          await loadAll();
          notificationsController.refresh();
        } catch (err) {
          showToast(err.message, "error");
        } finally {
          btn.disabled = false;
        }
      });
    });

    root.querySelectorAll("[data-accept-cita]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const id = Number(btn.dataset.acceptCita);
        btn.disabled = true;
        try {
          await citaService.aceptarReprogramacion(id);
          showToast(`Reprogramación aceptada para la cita #${id}.`, "success");
          await loadAll();
          notificationsController.refresh();
        } catch (err) {
          showToast(err.message, "error");
        } finally {
          btn.disabled = false;
        }
      });
    });

    root.querySelectorAll("[data-record-cita]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const cita = sourceList.find((x) => x.id_cita === Number(btn.dataset.recordCita));
        if (cita) openMedicalRecordCreateModal(cita);
      });
    });

    root.querySelectorAll("[data-cancel-cita]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const cita = sourceList.find((x) => x.id_cita === Number(btn.dataset.cancelCita));
        if (cita) openActionModal(cita, "cancel");
      });
    });

    root.querySelectorAll("[data-reprog-cita]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const cita = sourceList.find((x) => x.id_cita === Number(btn.dataset.reprogCita));
        if (cita) openActionModal(cita, "reprogram");
      });
    });
  }

  function renderCalendarList() {
    const listRoot = document.getElementById("vet-cal-list");
    if (!listRoot) return;

    const filtered = allCitas.filter((c) => {
      const matchDate = !selectedCalendarDate || toUtcDateKey(c.fecha_hora_cita) === selectedCalendarDate;
      const matchStatus = statusFilter === "todas" || c.estado_cita === statusFilter;
      return matchDate && matchStatus;
    });

    if (filtered.length === 0) {
      listRoot.innerHTML = `<div class="empty-state">${icons.calendar}<h3>Sin citas para este filtro</h3></div>`;
      return;
    }

    listRoot.innerHTML = filtered.map(renderCitaCard).join("");
    bindCitaCardEvents(listRoot, allCitas);
  }

  function draw() {
    container.innerHTML = `
      <div class="page-header">
        <div>
          <h2>Agenda y Calendario Veterinario</h2>
          <p>Gestiona solicitudes pendientes, citas confirmadas, reprogramaciones y registros clínicos.</p>
        </div>
        <div class="flex flex-wrap gap-2 items-center">
          ${
            isAdmin
              ? `<select id="admin-vet-filter" class="form-control" style="width: auto;" aria-label="Filtrar veterinario">
                   <option value="todos" ${selectedAdminVetId === "todos" ? "selected" : ""}>Todos los veterinarios</option>
                   ${veterinarios
                     .map(
                       (v) => `
                     <option value="${v.id_usuario}" ${
                         String(selectedAdminVetId) === String(v.id_usuario) ? "selected" : ""
                       }>
                       Dr(a). ${escapeHtml(v.nombre_usuario)} ${escapeHtml(v.apellido_usuario)}
                     </option>
                   `
                     )
                     .join("")}
                 </select>`
              : ""
          }
          <button type="button" class="btn btn-secondary" id="vet-refresh-btn">
            ${icons.refresh} Actualizar
          </button>
        </div>
      </div>

      <div class="tabs" role="tablist">
        <button type="button" class="tab-btn ${activeTab === "calendario" ? "active" : ""}" data-vet-tab="calendario">
          Calendario (${allCitas.length})
        </button>
        <button type="button" class="tab-btn ${activeTab === "pendientes" ? "active" : ""}" data-vet-tab="pendientes">
          Pendientes por confirmar (${pendingCitas.length})
        </button>
        <button type="button" class="tab-btn ${activeTab === "dia" ? "active" : ""}" data-vet-tab="dia">
          Agenda del día (${dayCitas.length})
        </button>
      </div>

      <div id="vet-tab-panel"></div>
    `;

    document.getElementById("vet-refresh-btn")?.addEventListener("click", loadAll);
    document.getElementById("admin-vet-filter")?.addEventListener("change", (e) => {
      selectedAdminVetId = e.target.value;
      loadAll();
    });

    container.querySelectorAll("[data-vet-tab]").forEach((btn) => {
      btn.addEventListener("click", () => {
        activeTab = btn.dataset.vetTab;
        draw();
      });
    });

    const panel = document.getElementById("vet-tab-panel");
    if (activeTab === "calendario") {
      panel.innerHTML = `
        <div class="grid-sidebar-split">
          <div id="vet-calendar-mount"></div>
          <div class="card">
            <div class="card-header">
              <div>
                <h3>Citas</h3>
                <span class="text-xs text-muted" id="vet-date-label">
                  ${selectedCalendarDate ? `Día: ${selectedCalendarDate}` : "Todas las fechas"}
                </span>
              </div>
              <select id="vet-status-filter" class="form-control" style="width: auto;">
                <option value="todas" ${statusFilter === "todas" ? "selected" : ""}>Todos los estados</option>
                <option value="pendiente" ${statusFilter === "pendiente" ? "selected" : ""}>Pendientes</option>
                <option value="confirmada" ${statusFilter === "confirmada" ? "selected" : ""}>Confirmadas</option>
                <option value="completada" ${statusFilter === "completada" ? "selected" : ""}>Completadas</option>
                <option value="cancelada" ${statusFilter === "cancelada" ? "selected" : ""}>Canceladas</option>
              </select>
            </div>
            <div class="card-body form-grid" id="vet-cal-list"></div>
          </div>
        </div>
      `;

      createCalendarComponent(document.getElementById("vet-calendar-mount"), {
        appointments: allCitas,
        selectedDate: selectedCalendarDate,
        onSelectDate(dateKey) {
          selectedCalendarDate = dateKey;
          const lbl = document.getElementById("vet-date-label");
          if (lbl) lbl.textContent = dateKey ? `Día: ${dateKey}` : "Todas las fechas";
          renderCalendarList();
        },
      });

      document.getElementById("vet-status-filter")?.addEventListener("change", (e) => {
        statusFilter = e.target.value;
        renderCalendarList();
      });

      renderCalendarList();
    } else if (activeTab === "pendientes") {
      if (pendingCitas.length === 0) {
        panel.innerHTML = `<div class="card"><div class="empty-state">${icons.check}<h3>¡Todo al día!</h3><p>No hay citas pendientes por confirmar.</p></div></div>`;
      } else {
        panel.innerHTML = `<div class="form-grid" id="vet-pending-list">${pendingCitas
          .map(renderCitaCard)
          .join("")}</div>`;
        bindCitaCardEvents(panel, pendingCitas);
      }
    } else {
      panel.innerHTML = `
        <div class="toolbar">
          <label class="form-label" for="vet-day-picker">Consultar fecha:</label>
          <input id="vet-day-picker" type="date" class="form-control" value="${dayTabDate}" />
          <button type="button" class="btn btn-secondary btn-sm" id="vet-day-today">Hoy</button>
        </div>
        ${
          dayCitas.length === 0
            ? `<div class="card"><div class="empty-state">${icons.calendar}<h3>Sin citas para el ${dayTabDate}</h3></div></div>`
            : `<div class="form-grid" id="vet-day-list">${dayCitas.map(renderCitaCard).join("")}</div>`
        }
      `;

      document.getElementById("vet-day-picker")?.addEventListener("change", async (e) => {
        dayTabDate = e.target.value || todayUtcDateKey();
        await loadAll();
      });
      document.getElementById("vet-day-today")?.addEventListener("click", async () => {
        dayTabDate = todayUtcDateKey();
        await loadAll();
      });
      bindCitaCardEvents(panel, dayCitas);
    }
  }

  await loadAll();
}
