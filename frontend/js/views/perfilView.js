/**
 * Vista de perfil propio para cualquier usuario autenticado (PATCH /usuarios/{id}).
 */

import { authState } from "../auth.js";
import { showToast } from "../components/toast.js";
import { ROLE_LABELS } from "../config.js";
import { usuarioService } from "../services/usuarioService.js";
import { escapeHtml } from "../utils/format.js";
import {
  validateEmail,
  validatePhone,
  validateUsername,
} from "../utils/validators.js";

export async function renderPerfilView(container) {
  const user = authState.getUser();
  if (!user) return;

  container.innerHTML = `
    <div class="page-header">
      <div>
        <h2>Mi Perfil</h2>
        <p>Consulta y actualiza tus datos personales de contacto.</p>
      </div>
      <span class="badge badge-info">Rol: ${escapeHtml(ROLE_LABELS[user.role_id] || user.role_id)}</span>
    </div>

    <div class="card" style="max-width: 680px;">
      <div class="card-header">
        <h3>Información de la cuenta</h3>
        <span class="text-xs text-muted">ID de usuario: #${user.id_usuario}</span>
      </div>
      <div class="card-body">
        <div id="perfil-error" class="alert alert-danger mb-4 hidden" role="alert"></div>
        <form id="perfil-form" class="form-grid" novalidate>
          <div class="form-row-2">
            <div class="form-group">
              <label class="form-label" for="perfil-nombre">Nombre</label>
              <input
                id="perfil-nombre"
                name="nombre_usuario"
                type="text"
                class="form-control"
                maxlength="50"
                value="${escapeHtml(user.nombre_usuario)}"
                required
              />
            </div>
            <div class="form-group">
              <label class="form-label" for="perfil-apellido">Apellido</label>
              <input
                id="perfil-apellido"
                name="apellido_usuario"
                type="text"
                class="form-control"
                maxlength="50"
                value="${escapeHtml(user.apellido_usuario)}"
                required
              />
            </div>
          </div>

          <div class="form-row-2">
            <div class="form-group">
              <label class="form-label" for="perfil-username">Nombre de usuario</label>
              <input
                id="perfil-username"
                name="username_usuario"
                type="text"
                class="form-control"
                minlength="3"
                maxlength="20"
                value="${escapeHtml(user.username_usuario)}"
                required
              />
            </div>
            <div class="form-group">
              <label class="form-label" for="perfil-telefono">Teléfono</label>
              <input
                id="perfil-telefono"
                name="telefono_usuario"
                type="tel"
                class="form-control"
                minlength="10"
                maxlength="15"
                value="${escapeHtml(user.telefono_usuario)}"
                required
              />
            </div>
          </div>

          <div class="form-group">
            <label class="form-label" for="perfil-email">Correo electrónico</label>
            <input
              id="perfil-email"
              name="email_usuario"
              type="email"
              class="form-control"
              value="${escapeHtml(user.email_usuario)}"
              required
            />
          </div>

          <div class="flex justify-between items-center mt-2">
            <span class="text-xs text-muted">Estado de cuenta: ${user.estado_usuario ? "Activa" : "Inactiva"}</span>
            <button type="submit" id="perfil-save-btn" class="btn btn-primary">
              Guardar cambios
            </button>
          </div>
        </form>
      </div>
    </div>
  `;

  const form = document.getElementById("perfil-form");
  const errBox = document.getElementById("perfil-error");
  const saveBtn = document.getElementById("perfil-save-btn");

  form?.addEventListener("submit", async (e) => {
    e.preventDefault();
    errBox.classList.add("hidden");

    const data = Object.fromEntries(new FormData(form).entries());
    const payload = {
      nombre_usuario: String(data.nombre_usuario || "").trim(),
      apellido_usuario: String(data.apellido_usuario || "").trim(),
      username_usuario: String(data.username_usuario || "").trim(),
      telefono_usuario: String(data.telefono_usuario || "").trim(),
      email_usuario: String(data.email_usuario || "").trim(),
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

    saveBtn.disabled = true;
    saveBtn.textContent = "Guardando…";

    try {
      const updated = await usuarioService.actualizar(user.id_usuario, payload);
      authState.setUser(updated);
      showToast("Perfil actualizado correctamente.", "success");
    } catch (err) {
      errBox.textContent = err.message;
      errBox.classList.remove("hidden");
    } finally {
      saveBtn.disabled = false;
      saveBtn.textContent = "Guardar cambios";
    }
  });
}
