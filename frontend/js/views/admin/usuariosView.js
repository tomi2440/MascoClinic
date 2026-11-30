/**
 * Panel de Administración — Gestión de Usuarios y Roles (Admin).
 */

import { authState } from "../../auth.js";
import { icons } from "../../components/icons.js";
import { openModal } from "../../components/modal.js";
import { showToast } from "../../components/toast.js";
import { ROLE_LABELS } from "../../config.js";
import { usuarioService } from "../../services/usuarioService.js";
import { escapeHtml } from "../../utils/format.js";
import {
  evaluatePasswordRules,
  isPasswordStrong,
  validateEmail,
  validatePhone,
  validateUsername,
} from "../../utils/validators.js";

export async function renderAdminUsuariosView(container) {
  const currentUser = authState.getUser();
  let users = [];
  let searchQuery = "";
  let roleFilter = "todos";
  let statusFilter = "todos";

  async function loadUsers() {
    container.innerHTML = `<div class="loading-state"><div class="spinner"></div><p>Cargando usuarios…</p></div>`;
    try {
      users = (await usuarioService.listarTodos()) || [];
      users.sort((a, b) => a.id_usuario - b.id_usuario);
      draw();
    } catch (err) {
      container.innerHTML = `<div class="alert alert-danger">${escapeHtml(err.message)}</div>`;
    }
  }

  function openCreateUserModal() {
    openModal({
      title: "Crear nuevo usuario",
      size: "lg",
      bodyHtml: `
        <div id="admin-user-err" class="alert alert-danger mb-4 hidden" role="alert"></div>
        <form id="admin-create-user-form" class="form-grid" novalidate>
          <div class="form-row-2">
            <div class="form-group">
              <label class="form-label" for="au-nombre">Nombre *</label>
              <input id="au-nombre" name="nombre_usuario" type="text" maxlength="50" class="form-control" required />
            </div>
            <div class="form-group">
              <label class="form-label" for="au-apellido">Apellido *</label>
              <input id="au-apellido" name="apellido_usuario" type="text" maxlength="50" class="form-control" required />
            </div>
          </div>

          <div class="form-row-2">
            <div class="form-group">
              <label class="form-label" for="au-username">Usuario *</label>
              <input id="au-username" name="username_usuario" type="text" minlength="3" maxlength="20" class="form-control" required />
            </div>
            <div class="form-group">
              <label class="form-label" for="au-telefono">Teléfono *</label>
              <input id="au-telefono" name="telefono_usuario" type="tel" minlength="10" maxlength="15" class="form-control" required />
            </div>
          </div>

          <div class="form-row-2">
            <div class="form-group">
              <label class="form-label" for="au-email">Correo electrónico *</label>
              <input id="au-email" name="email_usuario" type="email" class="form-control" required />
            </div>
            <div class="form-group">
              <label class="form-label" for="au-rol">Rol del sistema *</label>
              <select id="au-rol" name="role_id" class="form-control" required>
                <option value="veterinario">Veterinario</option>
                <option value="finanzas">Finanzas</option>
                <option value="cliente">Cliente</option>
                <option value="admin">Administrador</option>
              </select>
            </div>
          </div>

          <div class="form-group">
            <label class="form-label" for="au-pass">Contraseña *</label>
            <input id="au-pass" name="password_usuario" type="password" class="form-control" required />
            <ul class="password-rules" id="au-pass-rules">
              <li class="password-rule" data-rule="minLength"><span class="password-rule-dot"></span> Mínimo 8 caracteres</li>
              <li class="password-rule" data-rule="hasUpper"><span class="password-rule-dot"></span> Una mayúscula</li>
              <li class="password-rule" data-rule="hasLower"><span class="password-rule-dot"></span> Una minúscula</li>
              <li class="password-rule" data-rule="hasDigit"><span class="password-rule-dot"></span> Al menos un número</li>
            </ul>
          </div>

          <div class="flex justify-between gap-2 mt-2">
            <button type="button" class="btn btn-secondary" data-modal-close>Cancelar</button>
            <button type="submit" id="au-submit-btn" class="btn btn-primary">Crear usuario</button>
          </div>
        </form>
      `,
      onMount(dialog, close) {
        const form = dialog.querySelector("#admin-create-user-form");
        const errBox = dialog.querySelector("#admin-user-err");
        const submitBtn = dialog.querySelector("#au-submit-btn");
        const passInput = dialog.querySelector("#au-pass");
        const rulesList = dialog.querySelector("#au-pass-rules");

        passInput.addEventListener("input", () => {
          const rules = evaluatePasswordRules(passInput.value);
          Object.entries(rules).forEach(([k, v]) => {
            rulesList.querySelector(`[data-rule="${k}"]`)?.classList.toggle("valid", v);
          });
        });

        form.addEventListener("submit", async (e) => {
          e.preventDefault();
          errBox.classList.add("hidden");

          const fd = Object.fromEntries(new FormData(form).entries());
          const payload = {
            nombre_usuario: String(fd.nombre_usuario || "").trim(),
            apellido_usuario: String(fd.apellido_usuario || "").trim(),
            username_usuario: String(fd.username_usuario || "").trim(),
            telefono_usuario: String(fd.telefono_usuario || "").trim(),
            email_usuario: String(fd.email_usuario || "").trim(),
            role_id: String(fd.role_id || "cliente"),
            password_usuario: String(fd.password_usuario || ""),
          };

          if (!payload.nombre_usuario || !payload.apellido_usuario) {
            errBox.textContent = "Nombre y apellido son obligatorios.";
            errBox.classList.remove("hidden");
            return;
          }
          if (!validateUsername(payload.username_usuario)) {
            errBox.textContent = "El username debe tener entre 3 y 20 caracteres.";
            errBox.classList.remove("hidden");
            return;
          }
          if (!validatePhone(payload.telefono_usuario)) {
            errBox.textContent = "El teléfono debe tener entre 10 y 15 caracteres.";
            errBox.classList.remove("hidden");
            return;
          }
          if (!validateEmail(payload.email_usuario)) {
            errBox.textContent = "Ingresa un email válido.";
            errBox.classList.remove("hidden");
            return;
          }
          if (!isPasswordStrong(payload.password_usuario)) {
            errBox.textContent =
              "La contraseña debe cumplir todos los requisitos de seguridad.";
            errBox.classList.remove("hidden");
            return;
          }

          submitBtn.disabled = true;
          try {
            await usuarioService.crear(payload);
            showToast(
              `Usuario "${payload.username_usuario}" (${ROLE_LABELS[payload.role_id]}) creado.`,
              "success"
            );
            close();
            await loadUsers();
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

  function openEditUserModal(targetUser) {
    openModal({
      title: `Editar usuario #${targetUser.id_usuario} (${targetUser.username_usuario})`,
      bodyHtml: `
        <div id="edit-user-err" class="alert alert-danger mb-4 hidden" role="alert"></div>
        <form id="edit-user-form" class="form-grid" novalidate>
          <div class="form-row-2">
            <div class="form-group">
              <label class="form-label" for="eu-nombre">Nombre</label>
              <input id="eu-nombre" name="nombre_usuario" type="text" maxlength="50" class="form-control" value="${escapeHtml(targetUser.nombre_usuario)}" required />
            </div>
            <div class="form-group">
              <label class="form-label" for="eu-apellido">Apellido</label>
              <input id="eu-apellido" name="apellido_usuario" type="text" maxlength="50" class="form-control" value="${escapeHtml(targetUser.apellido_usuario)}" required />
            </div>
          </div>
          <div class="form-row-2">
            <div class="form-group">
              <label class="form-label" for="eu-username">Username</label>
              <input id="eu-username" name="username_usuario" type="text" minlength="3" maxlength="20" class="form-control" value="${escapeHtml(targetUser.username_usuario)}" required />
            </div>
            <div class="form-group">
              <label class="form-label" for="eu-telefono">Teléfono</label>
              <input id="eu-telefono" name="telefono_usuario" type="tel" minlength="10" maxlength="15" class="form-control" value="${escapeHtml(targetUser.telefono_usuario)}" required />
            </div>
          </div>
          <div class="form-group">
            <label class="form-label" for="eu-email">Correo electrónico</label>
            <input id="eu-email" name="email_usuario" type="email" class="form-control" value="${escapeHtml(targetUser.email_usuario)}" required />
          </div>
          <div class="flex justify-between gap-2 mt-2">
            <button type="button" class="btn btn-secondary" data-modal-close>Cancelar</button>
            <button type="submit" id="eu-submit-btn" class="btn btn-primary">Guardar cambios</button>
          </div>
        </form>
      `,
      onMount(dialog, close) {
        const form = dialog.querySelector("#edit-user-form");
        const errBox = dialog.querySelector("#edit-user-err");
        const submitBtn = dialog.querySelector("#eu-submit-btn");

        form.addEventListener("submit", async (e) => {
          e.preventDefault();
          errBox.classList.add("hidden");
          const fd = Object.fromEntries(new FormData(form).entries());
          const payload = {
            nombre_usuario: String(fd.nombre_usuario || "").trim(),
            apellido_usuario: String(fd.apellido_usuario || "").trim(),
            username_usuario: String(fd.username_usuario || "").trim(),
            telefono_usuario: String(fd.telefono_usuario || "").trim(),
            email_usuario: String(fd.email_usuario || "").trim(),
          };

          if (!payload.nombre_usuario || !payload.apellido_usuario) {
            errBox.textContent = "Nombre y apellido son obligatorios.";
            errBox.classList.remove("hidden");
            return;
          }
          if (!validateUsername(payload.username_usuario)) {
            errBox.textContent = "El usuario debe tener entre 3 y 20 caracteres.";
            errBox.classList.remove("hidden");
            return;
          }
          if (!validatePhone(payload.telefono_usuario)) {
            errBox.textContent = "El teléfono debe tener entre 10 y 15 caracteres.";
            errBox.classList.remove("hidden");
            return;
          }
          if (!validateEmail(payload.email_usuario)) {
            errBox.textContent = "Ingresa un correo electrónico válido.";
            errBox.classList.remove("hidden");
            return;
          }

          submitBtn.disabled = true;
          try {
            const updated = await usuarioService.actualizar(targetUser.id_usuario, payload);
            if (updated.id_usuario === currentUser.id_usuario) {
              authState.setUser(updated);
            }
            showToast("Usuario actualizado correctamente.", "success");
            close();
            await loadUsers();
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

  function getFilteredUsers() {
    const q = searchQuery.trim().toLowerCase();
    return users.filter((u) => {
      const matchSearch =
        !q ||
        u.nombre_usuario.toLowerCase().includes(q) ||
        u.apellido_usuario.toLowerCase().includes(q) ||
        u.username_usuario.toLowerCase().includes(q) ||
        u.email_usuario.toLowerCase().includes(q);
      const matchRole = roleFilter === "todos" || u.role_id === roleFilter;
      const matchStatus =
        statusFilter === "todos" ||
        (statusFilter === "activos" ? u.estado_usuario : !u.estado_usuario);
      return matchSearch && matchRole && matchStatus;
    });
  }

  function renderUsersTable() {
    const tableWrap = document.getElementById("admin-users-table-wrap");
    if (!tableWrap) return;

    const filtered = getFilteredUsers();
    tableWrap.innerHTML =
      filtered.length === 0
        ? `<div class="empty-state">${icons.users}<h3>No se encontraron usuarios</h3></div>`
        : `<table class="table">
            <thead>
              <tr>
                <th>ID</th>
                <th>Nombre completo</th>
                <th>Usuario / Correo</th>
                <th>Teléfono</th>
                <th>Rol</th>
                <th>Estado</th>
                <th>Acciones</th>
              </tr>
            </thead>
            <tbody>
              ${filtered
                .map(
                  (u) => `
                <tr>
                  <td>#${u.id_usuario}</td>
                  <td class="font-semibold">
                    ${escapeHtml(u.nombre_usuario)} ${escapeHtml(u.apellido_usuario)}
                    ${
                      u.id_usuario === currentUser.id_usuario
                        ? `<span class="badge badge-info">Tú</span>`
                        : ""
                    }
                  </td>
                  <td>
                    <div class="text-sm font-mono">${escapeHtml(u.username_usuario)}</div>
                    <div class="text-xs text-muted">${escapeHtml(u.email_usuario)}</div>
                  </td>
                  <td class="text-sm">${escapeHtml(u.telefono_usuario)}</td>
                  <td>
                    <span class="badge badge-neutral">${escapeHtml(
                      ROLE_LABELS[u.role_id] || u.role_id
                    )}</span>
                  </td>
                  <td>
                    <span class="badge ${u.estado_usuario ? "badge-success" : "badge-danger"}">
                      ${u.estado_usuario ? "Activo" : "Inactivo"}
                    </span>
                  </td>
                  <td>
                    <div class="flex flex-wrap gap-1">
                      <button type="button" class="btn btn-secondary btn-sm" data-edit-user="${u.id_usuario}">
                        Editar
                      </button>
                      ${
                        u.estado_usuario
                          ? `<button type="button" class="btn btn-danger btn-sm" data-toggle-user="${u.id_usuario}" data-active="1">
                               Desactivar
                             </button>`
                          : `<button type="button" class="btn btn-success btn-sm" data-toggle-user="${u.id_usuario}" data-active="0">
                               Activar
                             </button>`
                      }
                    </div>
                  </td>
                </tr>
              `
                )
                .join("")}
            </tbody>
          </table>`;

    tableWrap.querySelectorAll("[data-edit-user]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const target = users.find((u) => u.id_usuario === Number(btn.dataset.editUser));
        if (target) openEditUserModal(target);
      });
    });

    tableWrap.querySelectorAll("[data-toggle-user]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const id = Number(btn.dataset.toggleUser);
        const isActive = btn.dataset.active === "1";
        if (
          isActive &&
          id === currentUser.id_usuario &&
          !window.confirm("Estás a punto de desactivar tu propia cuenta de administrador. ¿Deseas continuar?")
        ) {
          return;
        }
        btn.disabled = true;
        try {
          if (isActive) {
            await usuarioService.desactivar(id);
            showToast(`Usuario #${id} desactivado.`, "info");
          } else {
            await usuarioService.activar(id);
            showToast(`Usuario #${id} activado.`, "success");
          }
          await loadUsers();
        } catch (err) {
          showToast(err.message, "error");
        } finally {
          btn.disabled = false;
        }
      });
    });
  }

  function draw() {
    const counts = {
      total: users.length,
      activos: users.filter((u) => u.estado_usuario).length,
      veterinarios: users.filter((u) => u.role_id === "veterinario").length,
      clientes: users.filter((u) => u.role_id === "cliente").length,
    };

    container.innerHTML = `
      <div class="page-header">
        <div>
          <h2>Administración de Usuarios</h2>
          <p>Gestiona cuentas del equipo clínico, finanzas, clientes y administradores.</p>
        </div>
        <button type="button" class="btn btn-primary" id="btn-admin-new-user">
          ${icons.plus} Crear usuario
        </button>
      </div>

      <section class="grid-kpi mb-4">
        <div class="kpi-card kpi-primary">
          <span class="kpi-label">Total usuarios</span>
          <span class="kpi-value">${counts.total}</span>
        </div>
        <div class="kpi-card kpi-success">
          <span class="kpi-label">Cuentas activas</span>
          <span class="kpi-value">${counts.activos}</span>
        </div>
        <div class="kpi-card kpi-primary">
          <span class="kpi-label">Veterinarios</span>
          <span class="kpi-value">${counts.veterinarios}</span>
        </div>
        <div class="kpi-card kpi-warning">
          <span class="kpi-label">Clientes</span>
          <span class="kpi-value">${counts.clientes}</span>
        </div>
      </section>

      <div class="toolbar">
        <input
          id="admin-user-search"
          type="search"
          class="form-control"
          style="min-width: 240px; flex: 1;"
          placeholder="Buscar por nombre, username o email…"
          value="${escapeHtml(searchQuery)}"
        />
        <select id="admin-role-filter" class="form-control" aria-label="Filtrar por rol">
          <option value="todos" ${roleFilter === "todos" ? "selected" : ""}>Todos los roles</option>
          <option value="admin" ${roleFilter === "admin" ? "selected" : ""}>Administrador</option>
          <option value="veterinario" ${roleFilter === "veterinario" ? "selected" : ""}>Veterinario</option>
          <option value="finanzas" ${roleFilter === "finanzas" ? "selected" : ""}>Finanzas</option>
          <option value="cliente" ${roleFilter === "cliente" ? "selected" : ""}>Cliente</option>
        </select>
        <select id="admin-status-filter" class="form-control" aria-label="Filtrar por estado">
          <option value="todos" ${statusFilter === "todos" ? "selected" : ""}>Todos los estados</option>
          <option value="activos" ${statusFilter === "activos" ? "selected" : ""}>Activos</option>
          <option value="inactivos" ${statusFilter === "inactivos" ? "selected" : ""}>Inactivos</option>
        </select>
      </div>

      <div class="card">
        <div class="table-responsive" id="admin-users-table-wrap"></div>
      </div>

      <section class="mt-6">
        <h3 class="mb-3">Accesos rápidos a módulos del sistema</h3>
        <div class="grid-kpi">
          <a href="#/veterinario/agenda" class="card card-body flex items-center gap-3">
            ${icons.calendar}
            <div>
              <div class="font-bold text-sm">Agenda y Citas</div>
              <div class="text-xs text-muted">Supervisar agenda clínica</div>
            </div>
          </a>
          <a href="#/veterinario/pacientes" class="card card-body flex items-center gap-3">
            ${icons.heart}
            <div>
              <div class="font-bold text-sm">Pacientes e Historial</div>
              <div class="text-xs text-muted">Registros médicos y mascotas</div>
            </div>
          </a>
          <a href="#/finanzas/dashboard" class="card card-body flex items-center gap-3">
            ${icons.chart}
            <div>
              <div class="font-bold text-sm">Dashboard Financiero</div>
              <div class="text-xs text-muted">Ingresos, ventas y movimientos</div>
            </div>
          </a>
          <a href="#/finanzas/inventario" class="card card-body flex items-center gap-3">
            ${icons.box}
            <div>
              <div class="font-bold text-sm">Inventario y Stock</div>
              <div class="text-xs text-muted">Productos y alertas</div>
            </div>
          </a>
        </div>
      </section>
    `;

    document.getElementById("btn-admin-new-user")?.addEventListener("click", openCreateUserModal);

    document.getElementById("admin-user-search")?.addEventListener("input", (e) => {
      searchQuery = e.target.value;
      renderUsersTable();
    });

    document.getElementById("admin-role-filter")?.addEventListener("change", (e) => {
      roleFilter = e.target.value;
      renderUsersTable();
    });

    document.getElementById("admin-status-filter")?.addEventListener("change", (e) => {
      statusFilter = e.target.value;
      renderUsersTable();
    });

    renderUsersTable();
  }

  await loadUsers();
}
