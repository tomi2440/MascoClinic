/**
 * Vista de Pacientes e Historial Biométrico para Veterinarios y Admin (RF03, RF08).
 * Permite consultar perfiles de mascotas, registrar datos médicos tras citas confirmadas
 * y editar registros existentes.
 */

import { authState } from "../../auth.js";
import { icons } from "../../components/icons.js";
import { openModal } from "../../components/modal.js";
import { showToast } from "../../components/toast.js";
import { ROLES } from "../../config.js";
import { citaService } from "../../services/citaService.js";
import { mascotaService } from "../../services/mascotaService.js";
import { registroService } from "../../services/registroService.js";
import { usuarioService } from "../../services/usuarioService.js";
import { escapeHtml, formatDateTimeUtc } from "../../utils/format.js";

export async function renderVeterinarioPacientesView(
  container,
  queryParams = new URLSearchParams()
) {
  const user = authState.getUser();
  const isAdmin = user.role_id === ROLES.ADMIN;

  let citas = [];
  let patients = [];
  let selectedPet = null;
  let records = [];
  const requestedPetId = Number(queryParams.get("mascota")) || null;

  async function fetchCitas() {
    if (isAdmin) {
      const vets = (await usuarioService.listarVeterinarios()) || [];
      const settled = await Promise.allSettled(
        vets.map((v) => citaService.listarPorVeterinario(v.id_usuario))
      );
      const merged = new Map();
      settled.forEach((r) => {
        if (r.status === "fulfilled" && Array.isArray(r.value)) {
          r.value.forEach((c) => merged.set(c.id_cita, c));
        }
      });
      citas = [...merged.values()];
    } else {
      citas = (await citaService.listarPorVeterinario(user.id_usuario)) || [];
    }
  }

  async function init() {
    container.innerHTML = `<div class="loading-state"><div class="spinner"></div><p>Cargando pacientes…</p></div>`;
    try {
      await fetchCitas();

      const uniquePetIds = [...new Set(citas.map((c) => c.id_mascota).filter(Boolean))];
      if (requestedPetId && !uniquePetIds.includes(requestedPetId)) {
        uniquePetIds.unshift(requestedPetId);
      }

      const settledPets = await Promise.allSettled(
        uniquePetIds.map((id) => mascotaService.obtenerPorId(id))
      );
      patients = settledPets
        .filter((r) => r.status === "fulfilled" && r.value)
        .map((r) => r.value);

      if (requestedPetId) {
        selectedPet = patients.find((p) => p.id_mascota === requestedPetId) || null;
      } else if (patients.length > 0) {
        selectedPet = patients[0];
      }

      if (selectedPet) {
        await loadRecordsForSelected();
      } else {
        draw();
      }
    } catch (err) {
      container.innerHTML = `<div class="alert alert-danger">${escapeHtml(err.message)}</div>`;
    }
  }

  async function loadRecordsForSelected() {
    if (!selectedPet) {
      records = [];
      draw();
      return;
    }
    try {
      records = (await registroService.obtenerHistorialMascota(selectedPet.id_mascota)) || [];
      records.sort((a, b) => new Date(b.fecha_registro) - new Date(a.fecha_registro));
    } catch (err) {
      records = [];
      showToast(err.message, "error");
    }
    draw();
  }

  function openRecordModal({ citaId = null, editRecord = null } = {}) {
    const isEdit = Boolean(editRecord);
    const confirmedForPet = selectedPet
      ? citas.filter(
          (c) => c.id_mascota === selectedPet.id_mascota && c.estado_cita === "confirmada"
        )
      : citas.filter((c) => c.estado_cita === "confirmada");

    openModal({
      title: isEdit
        ? `Editar registro médico #${editRecord.id_registro_medico}`
        : "Nuevo registro médico y biométrico",
      size: "lg",
      bodyHtml: `
        <div id="pac-reg-error" class="alert alert-danger mb-4 hidden" role="alert"></div>
        <form id="pac-reg-form" class="form-grid" novalidate>
          ${
            !isEdit
              ? `<div class="form-group">
                   <label class="form-label" for="pac-cita-id">Cita confirmada *</label>
                   ${
                     confirmedForPet.length > 0 && !citaId
                       ? `<select id="pac-cita-id" name="id_cita" class="form-control" required>
                            ${confirmedForPet
                              .map(
                                (c) => `
                              <option value="${c.id_cita}">
                                Cita #${c.id_cita} · ${escapeHtml(
                                  formatDateTimeUtc(c.fecha_hora_cita)
                                )} · ${escapeHtml(c.motivo_cita)}
                              </option>
                            `
                              )
                              .join("")}
                          </select>`
                       : `<input
                            id="pac-cita-id"
                            name="id_cita"
                            type="number"
                            min="1"
                            class="form-control"
                            value="${citaId || ""}"
                            placeholder="ID de la cita confirmada"
                            required
                          />`
                   }
                 </div>`
              : ""
          }
          <div class="form-row-2">
            <div class="form-group">
              <label class="form-label" for="pac-peso">Peso (kg) *</label>
              <input
                id="pac-peso"
                name="peso_mascota"
                type="number"
                step="0.1"
                min="0.1"
                class="form-control"
                value="${editRecord?.peso_mascota ?? ""}"
                required
              />
            </div>
            <div class="form-group">
              <label class="form-label" for="pac-temp">Temperatura (°C, 30–45)</label>
              <input
                id="pac-temp"
                name="temperatura_mascota"
                type="number"
                step="0.1"
                min="30"
                max="45"
                class="form-control"
                value="${editRecord?.temperatura_mascota ?? ""}"
              />
            </div>
          </div>

          <div class="form-group">
            <label class="form-label" for="pac-fc">Frecuencia cardíaca (lpm)</label>
            <input
              id="pac-fc"
              name="frecuencia_cardiaca"
              type="number"
              min="1"
              class="form-control"
              value="${editRecord?.frecuencia_cardiaca ?? ""}"
            />
          </div>

          <div class="form-group">
            <label class="form-label" for="pac-sintomas">Síntomas *</label>
            <textarea id="pac-sintomas" name="sintomas_mascota" rows="2" maxlength="255" class="form-control" required>${escapeHtml(
              editRecord?.sintomas_mascota || ""
            )}</textarea>
          </div>

          <div class="form-group">
            <label class="form-label" for="pac-diagnostico">Diagnóstico *</label>
            <textarea id="pac-diagnostico" name="diagnostico_mascota" rows="2" maxlength="255" class="form-control" required>${escapeHtml(
              editRecord?.diagnostico_mascota || ""
            )}</textarea>
          </div>

          <div class="form-group">
            <label class="form-label" for="pac-tratamiento">Tratamiento *</label>
            <textarea id="pac-tratamiento" name="tratamiento_mascota" rows="2" maxlength="255" class="form-control" required>${escapeHtml(
              editRecord?.tratamiento_mascota || ""
            )}</textarea>
          </div>

          <div class="flex justify-between gap-2 mt-2">
            <button type="button" class="btn btn-secondary" data-modal-close>Cancelar</button>
            <button type="submit" id="pac-reg-submit" class="btn btn-primary">
              ${isEdit ? "Actualizar registro" : "Guardar registro médico"}
            </button>
          </div>
        </form>
      `,
      onMount(dialog, close) {
        const form = dialog.querySelector("#pac-reg-form");
        const errBox = dialog.querySelector("#pac-reg-error");
        const submitBtn = dialog.querySelector("#pac-reg-submit");

        form.addEventListener("submit", async (e) => {
          e.preventDefault();
          errBox.classList.add("hidden");
          const fd = new FormData(form);

          const citaIdRaw = String(fd.get("id_cita") ?? "").trim();
          const parsedCitaId = Number(citaIdRaw);
          const pesoRaw = String(fd.get("peso_mascota") ?? "").trim();
          const peso = Number(pesoRaw);
          const tempRaw = String(fd.get("temperatura_mascota") || "").trim();
          const fcRaw = String(fd.get("frecuencia_cardiaca") || "").trim();
          const sintomas = String(fd.get("sintomas_mascota") || "").trim();
          const diagnostico = String(fd.get("diagnostico_mascota") || "").trim();
          const tratamiento = String(fd.get("tratamiento_mascota") || "").trim();

          if (!isEdit && (citaIdRaw === "" || !Number.isInteger(parsedCitaId) || parsedCitaId <= 0)) {
            errBox.textContent = "Indica un ID de cita confirmada válido (entero mayor a 0).";
            errBox.classList.remove("hidden");
            return;
          }
          if (pesoRaw === "" || !Number.isFinite(peso) || peso <= 0) {
            errBox.textContent = "El peso debe ser un número mayor a 0 kg.";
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
            errBox.textContent = "Completa síntomas, diagnóstico y tratamiento.";
            errBox.classList.remove("hidden");
            return;
          }

          const payload = {
            peso_mascota: peso,
            sintomas_mascota: sintomas,
            diagnostico_mascota: diagnostico,
            tratamiento_mascota: tratamiento,
          };
          if (tempRaw !== "") payload.temperatura_mascota = temperatura;
          if (fcRaw !== "") payload.frecuencia_cardiaca = frecuenciaCardiaca;

          submitBtn.disabled = true;
          try {
            if (isEdit) {
              await registroService.actualizar(editRecord.id_registro_medico, payload);
              showToast("Registro médico actualizado.", "success");
            } else {
              payload.id_cita = parsedCitaId;
              await registroService.crear(payload);
              showToast("Registro médico creado y cita completada.", "success");
            }
            close();
            await fetchCitas();
            await loadRecordsForSelected();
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

  function draw() {
    const confirmedForSelected = selectedPet
      ? citas.filter(
          (c) => c.id_mascota === selectedPet.id_mascota && c.estado_cita === "confirmada"
        )
      : [];

    container.innerHTML = `
      <div class="page-header">
        <div>
          <h2>Pacientes e Historial Biométrico</h2>
          <p>Consulta perfiles de pacientes, registra evaluaciones de citas confirmadas y revisa historiales.</p>
        </div>
        <button type="button" class="btn btn-primary" id="btn-new-record-general">
          ${icons.plus} Nuevo registro médico
        </button>
      </div>

      <div class="card mb-4">
        <div class="card-body flex flex-wrap gap-3 items-center">
          <form id="search-pet-id-form" class="flex items-center gap-2">
            <label class="form-label text-xs" for="lookup-pet-id">Buscar mascota ID:</label>
            <input id="lookup-pet-id" type="number" min="1" class="form-control" style="width: 110px;" placeholder="Ej. 1" required />
            <button type="submit" class="btn btn-secondary btn-sm">Buscar</button>
          </form>

          <form id="search-owner-id-form" class="flex items-center gap-2">
            <label class="form-label text-xs" for="lookup-owner-id">Mascotas por Cliente ID:</label>
            <input id="lookup-owner-id" type="number" min="1" class="form-control" style="width: 110px;" placeholder="Ej. 2" required />
            <button type="submit" class="btn btn-secondary btn-sm">Listar</button>
          </form>
        </div>
      </div>

      <div class="grid-sidebar-split">
        <aside class="card">
          <div class="card-header">
            <h3>Pacientes (${patients.length})</h3>
          </div>
          <div class="card-body form-grid">
            ${
              patients.length === 0
                ? `<p class="text-sm text-muted">Aún no hay pacientes cargados desde tu agenda. Usa el buscador superior por ID de mascota o propietario.</p>`
                : patients
                    .map(
                      (p) => `
                  <button
                    type="button"
                    class="appointment-item"
                    style="text-align: left; cursor: pointer; ${
                      selectedPet?.id_mascota === p.id_mascota
                        ? "border-color: var(--color-primary); background: var(--color-primary-soft);"
                        : ""
                    }"
                    data-select-pet="${p.id_mascota}"
                  >
                    <div class="flex justify-between items-center w-full">
                      <strong>${escapeHtml(p.nombre_mascota)}</strong>
                      <span class="badge ${p.estado_mascota ? "badge-success" : "badge-neutral"}">
                        #${p.id_mascota}
                      </span>
                    </div>
                    <span class="text-xs text-muted">
                      ${escapeHtml(p.especie_mascota)} · ${escapeHtml(p.raza_mascota)} · ${p.edad_mascota} años · Propietario #${p.id_usuario}
                    </span>
                  </button>
                `
                    )
                    .join("")
            }
          </div>
        </aside>

        <section>
          ${
            !selectedPet
              ? `<div class="card"><div class="empty-state">${icons.heart}<h3>Selecciona un paciente</h3><p>Elige una mascota de la lista o búscala por su ID para consultar su historial biométrico.</p></div></div>`
              : `
                <div class="card mb-4">
                  <div class="card-header">
                    <div>
                      <h3>${escapeHtml(selectedPet.nombre_mascota)} <span class="text-xs text-muted">#${selectedPet.id_mascota}</span></h3>
                      <p class="text-xs text-muted">
                        ${escapeHtml(selectedPet.especie_mascota)} · ${escapeHtml(
                  selectedPet.raza_mascota
                )} · ${selectedPet.edad_mascota} ${selectedPet.edad_mascota === 1 ? "año" : "años"} · Propietario ID #${selectedPet.id_usuario}
                      </p>
                    </div>
                    <span class="badge ${selectedPet.estado_mascota ? "badge-success" : "badge-neutral"}">
                      ${selectedPet.estado_mascota ? "Activo" : "Inactivo"}
                    </span>
                  </div>

                  ${
                    confirmedForSelected.length > 0
                      ? `<div class="card-body">
                           <h4 class="text-sm font-bold mb-3">Citas confirmadas listas para consulta:</h4>
                           <div class="form-grid">
                             ${confirmedForSelected
                               .map(
                                 (c) => `
                               <div class="alert alert-info">
                                 <div>
                                   <strong>Cita #${c.id_cita}</strong> · ${escapeHtml(
                                   formatDateTimeUtc(c.fecha_hora_cita)
                                 )}
                                   <div class="text-xs">${escapeHtml(c.motivo_cita)}</div>
                                 </div>
                                 <button type="button" class="btn btn-primary btn-sm" data-create-for-cita="${c.id_cita}">
                                   Registrar consulta
                                 </button>
                               </div>
                             `
                               )
                               .join("")}
                           </div>
                         </div>`
                      : ""
                  }
                </div>

                <h3 class="mb-3">Historial médico (${records.length})</h3>
                ${
                  records.length === 0
                    ? `<div class="card"><div class="empty-state">${icons.clipboard}<h3>Sin registros médicos aún</h3><p>Cuando registres una consulta confirmada para ${escapeHtml(
                        selectedPet.nombre_mascota
                      )}, aparecerá aquí.</p></div></div>`
                    : `<div class="timeline">
                        ${records
                          .map(
                            (reg) => `
                          <article class="timeline-card">
                            <div class="flex justify-between items-center flex-wrap gap-2">
                              <strong>Registro #${reg.id_registro_medico} · Cita #${reg.id_cita}</strong>
                              <div class="flex items-center gap-2">
                                <span class="text-xs text-muted">${escapeHtml(
                                  formatDateTimeUtc(reg.fecha_registro)
                                )}</span>
                                <button type="button" class="btn btn-secondary btn-sm" data-edit-rec="${reg.id_registro_medico}">
                                  Editar
                                </button>
                              </div>
                            </div>
                            <div class="metrics-row">
                              <div class="metric-pill"><span class="text-muted">Peso</span><strong>${reg.peso_mascota} kg</strong></div>
                              <div class="metric-pill"><span class="text-muted">Temperatura</span><strong>${
                                reg.temperatura_mascota != null ? `${reg.temperatura_mascota} °C` : "—"
                              }</strong></div>
                              <div class="metric-pill"><span class="text-muted">Frec. cardíaca</span><strong>${
                                reg.frecuencia_cardiaca != null ? `${reg.frecuencia_cardiaca} lpm` : "—"
                              }</strong></div>
                            </div>
                            <div class="form-grid" style="gap: 0.5rem;">
                              <div><span class="text-xs font-bold text-muted">SÍNTOMAS:</span> <span class="text-sm">${escapeHtml(reg.sintomas_mascota)}</span></div>
                              <div><span class="text-xs font-bold text-muted">DIAGNÓSTICO:</span> <span class="text-sm">${escapeHtml(reg.diagnostico_mascota)}</span></div>
                              <div><span class="text-xs font-bold text-muted">TRATAMIENTO:</span> <span class="text-sm">${escapeHtml(reg.tratamiento_mascota)}</span></div>
                            </div>
                          </article>
                        `
                          )
                          .join("")}
                      </div>`
                }
              `
          }
        </section>
      </div>
    `;

    document.getElementById("btn-new-record-general")?.addEventListener("click", () => {
      openRecordModal();
    });

    document.getElementById("search-pet-id-form")?.addEventListener("submit", async (e) => {
      e.preventDefault();
      const id = Number(document.getElementById("lookup-pet-id")?.value);
      if (!id) return;
      try {
        const pet = await mascotaService.obtenerPorId(id);
        if (!patients.some((p) => p.id_mascota === pet.id_mascota)) {
          patients.unshift(pet);
        }
        selectedPet = pet;
        await loadRecordsForSelected();
      } catch (err) {
        showToast(err.message, "error");
      }
    });

    document.getElementById("search-owner-id-form")?.addEventListener("submit", async (e) => {
      e.preventDefault();
      const ownerId = Number(document.getElementById("lookup-owner-id")?.value);
      if (!ownerId) return;
      try {
        const list = (await mascotaService.listar(ownerId)) || [];
        if (list.length === 0) {
          showToast(`El usuario #${ownerId} no tiene mascotas activas registradas.`, "info");
          return;
        }
        list.forEach((pet) => {
          if (!patients.some((p) => p.id_mascota === pet.id_mascota)) {
            patients.unshift(pet);
          }
        });
        selectedPet = list[0];
        await loadRecordsForSelected();
      } catch (err) {
        showToast(err.message, "error");
      }
    });

    container.querySelectorAll("[data-select-pet]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const id = Number(btn.dataset.selectPet);
        selectedPet = patients.find((p) => p.id_mascota === id) || null;
        await loadRecordsForSelected();
      });
    });

    container.querySelectorAll("[data-create-for-cita]").forEach((btn) => {
      btn.addEventListener("click", () => {
        openRecordModal({ citaId: Number(btn.dataset.createForCita) });
      });
    });

    container.querySelectorAll("[data-edit-rec]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const rec = records.find(
          (r) => r.id_registro_medico === Number(btn.dataset.editRec)
        );
        if (rec) openRecordModal({ editRecord: rec });
      });
    });
  }

  await init();
}
