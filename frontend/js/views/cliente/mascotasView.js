/**
 * Vista de Gestión de Mascotas (RF08).
 * Permite crear, ver, editar, desactivar y reactivar perfiles de mascotas.
 */

import { authState } from "../../auth.js";
import { icons } from "../../components/icons.js";
import { openModal } from "../../components/modal.js";
import { showToast } from "../../components/toast.js";
import { ROLES, STORAGE_KEYS } from "../../config.js";
import { mascotaService } from "../../services/mascotaService.js";
import { escapeHtml } from "../../utils/format.js";

function getInactiveStorageKey(userId) {
  return `${STORAGE_KEYS.INACTIVE_PETS_PREFIX}${userId}`;
}

function loadTrackedInactiveIds(userId) {
  try {
    const raw = localStorage.getItem(getInactiveStorageKey(userId));
    const parsed = raw ? JSON.parse(raw) : [];
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

function saveTrackedInactiveIds(userId, ids) {
  const unique = [...new Set(ids.map(Number).filter((n) => Number.isInteger(n) && n > 0))];
  localStorage.setItem(getInactiveStorageKey(userId), JSON.stringify(unique));
}

export async function renderMascotasView(container) {
  const user = authState.getUser();
  const isAdmin = user?.role_id === ROLES.ADMIN;

  let activePets = [];
  let inactivePets = [];
  let targetOwnerId = user.id_usuario;

  async function loadPets() {
    container.innerHTML = `<div class="loading-state"><div class="spinner"></div><p>Cargando mascotas…</p></div>`;
    try {
      activePets = await mascotaService.listar(isAdmin ? targetOwnerId : null);

      // Consultar estado real de mascotas desactivadas conocidas para poder reactivarlas
      const trackedIds = loadTrackedInactiveIds(targetOwnerId);
      const settled = await Promise.allSettled(
        trackedIds.map((id) => mascotaService.obtenerPorId(id))
      );
      inactivePets = settled
        .filter((r) => r.status === "fulfilled" && r.value && !r.value.estado_mascota)
        .map((r) => r.value);

      // Limpiar de localStorage las que ya están activas o ya no existen
      saveTrackedInactiveIds(
        targetOwnerId,
        inactivePets.map((p) => p.id_mascota)
      );

      draw();
    } catch (err) {
      container.innerHTML = `<div class="alert alert-danger">${escapeHtml(err.message)}</div>`;
    }
  }

  function openPetFormModal(pet = null) {
    const isEdit = Boolean(pet);
    openModal({
      title: isEdit ? `Editar mascota: ${pet.nombre_mascota}` : "Registrar nueva mascota",
      bodyHtml: `
        <div id="pet-modal-error" class="alert alert-danger mb-4 hidden" role="alert"></div>
        <form id="pet-form" class="form-grid" novalidate>
          <div class="form-group">
            <label class="form-label" for="pet-nombre">Nombre</label>
            <input
              id="pet-nombre"
              name="nombre_mascota"
              type="text"
              class="form-control"
              maxlength="50"
              value="${escapeHtml(pet?.nombre_mascota || "")}"
              required
            />
          </div>
          <div class="form-row-2">
            <div class="form-group">
              <label class="form-label" for="pet-especie">Especie</label>
              <input
                id="pet-especie"
                name="especie_mascota"
                type="text"
                class="form-control"
                maxlength="50"
                placeholder="Ej. Perro, Gato, Conejo"
                value="${escapeHtml(pet?.especie_mascota || "")}"
                required
              />
            </div>
            <div class="form-group">
              <label class="form-label" for="pet-raza">Raza</label>
              <input
                id="pet-raza"
                name="raza_mascota"
                type="text"
                class="form-control"
                maxlength="50"
                placeholder="Ej. Labrador, Mestizo"
                value="${escapeHtml(pet?.raza_mascota || "")}"
                required
              />
            </div>
          </div>
          <div class="form-row-2">
            <div class="form-group">
              <label class="form-label" for="pet-edad">Edad (años)</label>
              <input
                id="pet-edad"
                name="edad_mascota"
                type="number"
                min="0"
                max="60"
                class="form-control"
                value="${pet?.edad_mascota ?? 0}"
                required
              />
            </div>
            ${
              isAdmin && !isEdit
                ? `<div class="form-group">
                     <label class="form-label" for="pet-owner">ID Propietario (opcional)</label>
                     <input
                       id="pet-owner"
                       name="id_usuario"
                       type="number"
                       min="1"
                       class="form-control"
                       value="${targetOwnerId}"
                     />
                   </div>`
                : ""
            }
          </div>
          <div class="flex justify-between gap-2 mt-2">
            <button type="button" class="btn btn-secondary" data-modal-close>Cancelar</button>
            <button type="submit" id="pet-submit-btn" class="btn btn-primary">
              ${isEdit ? "Guardar cambios" : "Registrar mascota"}
            </button>
          </div>
        </form>
      `,
      onMount(dialog, close) {
        const form = dialog.querySelector("#pet-form");
        const errBox = dialog.querySelector("#pet-modal-error");
        const submitBtn = dialog.querySelector("#pet-submit-btn");

        form.addEventListener("submit", async (e) => {
          e.preventDefault();
          errBox.classList.add("hidden");

          const data = Object.fromEntries(new FormData(form).entries());
          const edadRaw = String(data.edad_mascota ?? "").trim();
          const edad = Number(edadRaw);
          const payload = {
            nombre_mascota: String(data.nombre_mascota || "").trim(),
            especie_mascota: String(data.especie_mascota || "").trim(),
            raza_mascota: String(data.raza_mascota || "").trim(),
            edad_mascota: edad,
          };

          if (
            !payload.nombre_mascota ||
            !payload.especie_mascota ||
            !payload.raza_mascota ||
            edadRaw === "" ||
            !Number.isInteger(edad) ||
            edad < 0
          ) {
            errBox.textContent = "Completa todos los campos con valores válidos (edad entera >= 0).";
            errBox.classList.remove("hidden");
            return;
          }

          if (isAdmin && !isEdit && data.id_usuario) {
            payload.id_usuario = Number(data.id_usuario);
          }

          submitBtn.disabled = true;
          try {
            if (isEdit) {
              await mascotaService.actualizar(pet.id_mascota, payload);
              showToast(`Mascota "${payload.nombre_mascota}" actualizada.`, "success");
            } else {
              await mascotaService.crear(payload);
              showToast(`Mascota "${payload.nombre_mascota}" registrada.`, "success");
            }
            close();
            await loadPets();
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

  function openReactivateByIdModal() {
    openModal({
      title: "Reactivar mascota por ID",
      bodyHtml: `
        <p class="text-sm text-muted mb-4">
          Si desactivaste una mascota anteriormente en otro dispositivo, ingresa su ID para volver a activarla.
        </p>
        <div id="reactivate-error" class="alert alert-danger mb-4 hidden" role="alert"></div>
        <form id="reactivate-form" class="form-grid">
          <div class="form-group">
            <label class="form-label" for="reactivate-pet-id">ID de la mascota</label>
            <input id="reactivate-pet-id" name="id_mascota" type="number" min="1" class="form-control" required />
          </div>
          <div class="flex justify-between gap-2">
            <button type="button" class="btn btn-secondary" data-modal-close>Cancelar</button>
            <button type="submit" id="reactivate-submit-btn" class="btn btn-success">Activar mascota</button>
          </div>
        </form>
      `,
      onMount(dialog, close) {
        const form = dialog.querySelector("#reactivate-form");
        const errBox = dialog.querySelector("#reactivate-error");
        const submitBtn = dialog.querySelector("#reactivate-submit-btn");
        form.addEventListener("submit", async (e) => {
          e.preventDefault();
          errBox.classList.add("hidden");
          const rawId = String(new FormData(form).get("id_mascota") ?? "").trim();
          const id = Number(rawId);
          if (rawId === "" || !Number.isInteger(id) || id <= 0) {
            errBox.textContent = "Ingresa un ID de mascota válido (entero mayor a 0).";
            errBox.classList.remove("hidden");
            return;
          }
          submitBtn.disabled = true;
          try {
            const pet = await mascotaService.activar(id);
            showToast(`Mascota "${pet.nombre_mascota}" reactivada correctamente.`, "success");
            close();
            await loadPets();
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
    container.innerHTML = `
      <div class="page-header">
        <div>
          <h2>Mis Mascotas</h2>
          <p>Administra los perfiles de tus compañeros peludos y accede a su historial médico.</p>
        </div>
        <div class="flex flex-wrap gap-2">
          <button type="button" class="btn btn-secondary" id="btn-reactivate-id">
            Reactivar por ID
          </button>
          <button type="button" class="btn btn-primary" id="btn-new-pet">
            ${icons.plus} Registrar mascota
          </button>
        </div>
      </div>

      ${
        isAdmin
          ? `<div class="toolbar">
               <label class="form-label" for="admin-owner-filter">Ver mascotas de usuario ID:</label>
               <input id="admin-owner-filter" type="number" min="1" class="form-control" value="${targetOwnerId}" style="width: 120px;" />
               <button type="button" class="btn btn-secondary btn-sm" id="btn-filter-owner">Consultar</button>
             </div>`
          : ""
      }

      ${
        activePets.length === 0
          ? `<div class="card">
               <div class="empty-state">
                 ${icons.paw}
                 <h3>Aún no tienes mascotas activas registradas</h3>
                 <p>Registra tu primera mascota para poder agendar citas veterinarias y llevar su historial.</p>
                 <button type="button" class="btn btn-primary" id="btn-empty-new-pet">
                   ${icons.plus} Registrar primera mascota
                 </button>
               </div>
             </div>`
          : `<div class="grid-cards">
              ${activePets
                .map(
                  (pet) => `
                <article class="card">
                  <div class="card-header">
                    <div>
                      <h3>${escapeHtml(pet.nombre_mascota)}</h3>
                      <span class="text-xs text-muted">ID #${pet.id_mascota}</span>
                    </div>
                    <span class="badge badge-success">Activa</span>
                  </div>
                  <div class="card-body">
                    <div class="metrics-row" style="margin-top: 0;">
                      <div class="metric-pill">
                        <span class="text-muted">Especie</span>
                        <strong>${escapeHtml(pet.especie_mascota)}</strong>
                      </div>
                      <div class="metric-pill">
                        <span class="text-muted">Raza</span>
                        <strong>${escapeHtml(pet.raza_mascota)}</strong>
                      </div>
                      <div class="metric-pill">
                        <span class="text-muted">Edad</span>
                        <strong>${pet.edad_mascota} ${pet.edad_mascota === 1 ? "año" : "años"}</strong>
                      </div>
                    </div>
                  </div>
                  <div class="card-footer">
                    <a
                      href="${
                        isAdmin
                          ? `#/veterinario/pacientes?mascota=${pet.id_mascota}`
                          : `#/cliente/historial?mascota=${pet.id_mascota}`
                      }"
                      class="btn btn-ghost btn-sm"
                    >
                      ${icons.clipboard} Historial
                    </a>
                    <button type="button" class="btn btn-secondary btn-sm" data-edit-pet="${pet.id_mascota}">
                      Editar
                    </button>
                    <button type="button" class="btn btn-danger btn-sm" data-deactivate-pet="${pet.id_mascota}">
                      Desactivar
                    </button>
                  </div>
                </article>
              `
                )
                .join("")}
            </div>`
      }

      ${
        inactivePets.length > 0
          ? `<section class="mt-6">
               <h3 class="mb-3">Mascotas desactivadas</h3>
               <div class="grid-cards">
                 ${inactivePets
                   .map(
                     (pet) => `
                   <article class="card" style="opacity: 0.85;">
                     <div class="card-header">
                       <div>
                         <h3>${escapeHtml(pet.nombre_mascota)}</h3>
                         <span class="text-xs text-muted">ID #${pet.id_mascota} · ${escapeHtml(
                       pet.especie_mascota
                     )} (${escapeHtml(pet.raza_mascota)})</span>
                       </div>
                       <span class="badge badge-neutral">Inactiva</span>
                     </div>
                     <div class="card-footer">
                       <button type="button" class="btn btn-success btn-sm" data-activate-pet="${pet.id_mascota}">
                         Reactivar mascota
                       </button>
                     </div>
                   </article>
                 `
                   )
                   .join("")}
               </div>
             </section>`
          : ""
      }
    `;

    document.getElementById("btn-new-pet")?.addEventListener("click", () => openPetFormModal());
    document.getElementById("btn-empty-new-pet")?.addEventListener("click", () => openPetFormModal());
    document.getElementById("btn-reactivate-id")?.addEventListener("click", openReactivateByIdModal);

    document.getElementById("btn-filter-owner")?.addEventListener("click", () => {
      const val = Number(document.getElementById("admin-owner-filter")?.value);
      if (val > 0) {
        targetOwnerId = val;
        loadPets();
      }
    });

    container.querySelectorAll("[data-edit-pet]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const id = Number(btn.getAttribute("data-edit-pet"));
        const pet = activePets.find((p) => p.id_mascota === id);
        if (pet) openPetFormModal(pet);
      });
    });

    container.querySelectorAll("[data-deactivate-pet]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const id = Number(btn.getAttribute("data-deactivate-pet"));
        const pet = activePets.find((p) => p.id_mascota === id);
        if (!window.confirm(`¿Desactivar el perfil de "${pet?.nombre_mascota || id}"? Podrás reactivarlo luego.`)) {
          return;
        }
        btn.disabled = true;
        try {
          await mascotaService.desactivar(id);
          const tracked = loadTrackedInactiveIds(targetOwnerId);
          tracked.push(id);
          saveTrackedInactiveIds(targetOwnerId, tracked);
          showToast("Mascota desactivada correctamente.", "info");
          await loadPets();
        } catch (err) {
          showToast(err.message, "error");
        } finally {
          btn.disabled = false;
        }
      });
    });

    container.querySelectorAll("[data-activate-pet]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const id = Number(btn.getAttribute("data-activate-pet"));
        btn.disabled = true;
        try {
          await mascotaService.activar(id);
          showToast("Mascota reactivada correctamente.", "success");
          await loadPets();
        } catch (err) {
          showToast(err.message, "error");
        } finally {
          btn.disabled = false;
        }
      });
    });
  }

  await loadPets();
}
