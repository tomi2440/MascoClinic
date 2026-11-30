/**
 * Vista de Landing, Inicio de Sesión y Registro Público de Clientes (RF01).
 */

import { authState } from "../auth.js";
import { icons } from "../components/icons.js";
import { showToast } from "../components/toast.js";
import { escapeHtml } from "../utils/format.js";
import {
  evaluatePasswordRules,
  isPasswordStrong,
  validateEmail,
  validatePhone,
  validateUsername,
} from "../utils/validators.js";

export function renderAuthView(initialMode = "login") {
  const app = document.getElementById("app");
  let mode = initialMode === "register" ? "register" : "login";

  function render() {
    app.innerHTML = `
      <div class="auth-page">
        <section class="auth-hero" aria-label="Bienvenida a MascoClinic">
          <div class="auth-hero-brand">
            <span class="brand-logo">${icons.paw}</span>
            <div>
              <div class="brand-title" style="color: #fff;">MascoClinic</div>
              <div style="font-size: 0.8rem; opacity: 0.85;">Clínica Veterinaria Integral</div>
            </div>
          </div>

          <div class="auth-hero-content">
            <h1>Cuidamos la salud de tus mascotas con precisión y cercanía</h1>
            <p>
              Gestiona citas veterinarias con disponibilidad en tiempo real, consulta
              el historial médico y biométrico de tus compañeros y compra en nuestra
              tienda especializada desde un solo lugar.
            </p>
            <ul class="auth-features">
              <li>${icons.calendar} <span>Agenda citas sin solapamientos en bloques de 30 minutos</span></li>
              <li>${icons.heart} <span>Historial biométrico completo: peso, temperatura y tratamientos</span></li>
              <li>${icons.shop} <span>Tienda veterinaria integrada con control de inventario en vivo</span></li>
              <li>${icons.bell} <span>Recordatorios automáticos y notificaciones internas en tiempo real</span></li>
            </ul>
          </div>

          <p style="font-size: 0.78rem; opacity: 0.8;">
            MascoClinic · Plataforma de gestión clínica y comercial
          </p>
        </section>

        <main id="main-content" class="auth-panel" tabindex="-1">
          <div class="auth-card">
            <div class="auth-tabs" role="tablist" aria-label="Acceso a la cuenta">
              <button
                type="button"
                role="tab"
                class="auth-tab ${mode === "login" ? "active" : ""}"
                aria-selected="${mode === "login"}"
                data-auth-tab="login"
              >
                Iniciar sesión
              </button>
              <button
                type="button"
                role="tab"
                class="auth-tab ${mode === "register" ? "active" : ""}"
                aria-selected="${mode === "register"}"
                data-auth-tab="register"
              >
                Crear cuenta cliente
              </button>
            </div>

            <div id="auth-error-box" class="alert alert-danger mb-4 hidden" role="alert"></div>

            ${mode === "login" ? renderLoginForm() : renderRegisterForm()}
          </div>
        </main>
      </div>
    `;

    app.querySelectorAll("[data-auth-tab]").forEach((btn) => {
      btn.addEventListener("click", () => {
        mode = btn.getAttribute("data-auth-tab");
        window.location.hash = mode === "register" ? "#/registro" : "#/login";
      });
    });

    if (mode === "login") {
      bindLoginEvents();
    } else {
      bindRegisterEvents();
    }
  }

  function showFormError(message) {
    const box = document.getElementById("auth-error-box");
    if (!box) return;
    if (!message) {
      box.classList.add("hidden");
      box.textContent = "";
      return;
    }
    box.textContent = message;
    box.classList.remove("hidden");
  }

  function renderLoginForm() {
    return `
      <div class="mb-4">
        <h2>Bienvenido de nuevo</h2>
        <p class="text-sm text-muted mt-2">
          Ingresa con tu nombre de usuario o correo electrónico.
        </p>
      </div>

      <form id="login-form" class="form-grid" novalidate>
        <div class="form-group">
          <label class="form-label" for="login-identifier">Usuario o correo electrónico</label>
          <input
            id="login-identifier"
            name="username"
            type="text"
            class="form-control"
            autocomplete="username"
            placeholder="ej. maria.gomez o maria@correo.com"
            required
          />
        </div>

        <div class="form-group">
          <label class="form-label" for="login-password">Contraseña</label>
          <input
            id="login-password"
            name="password"
            type="password"
            class="form-control"
            autocomplete="current-password"
            placeholder="Ingresa tu contraseña"
            required
          />
        </div>

        <button type="submit" id="login-submit" class="btn btn-primary btn-lg w-full">
          Iniciar sesión
        </button>
      </form>
    `;
  }

  function renderRegisterForm() {
    return `
      <div class="mb-4">
        <h2>Registro de cliente</h2>
        <p class="text-sm text-muted mt-2">
          Crea tu cuenta para registrar tus mascotas, agendar citas y comprar en la tienda.
        </p>
      </div>

      <form id="register-form" class="form-grid" novalidate>
        <div class="form-row-2">
          <div class="form-group">
            <label class="form-label" for="reg-nombre">Nombre</label>
            <input
              id="reg-nombre"
              name="nombre_usuario"
              type="text"
              class="form-control"
              maxlength="50"
              required
            />
          </div>
          <div class="form-group">
            <label class="form-label" for="reg-apellido">Apellido</label>
            <input
              id="reg-apellido"
              name="apellido_usuario"
              type="text"
              class="form-control"
              maxlength="50"
              required
            />
          </div>
        </div>

        <div class="form-row-2">
          <div class="form-group">
            <label class="form-label" for="reg-username">Usuario</label>
            <input
              id="reg-username"
              name="username_usuario"
              type="text"
              class="form-control"
              minlength="3"
              maxlength="20"
              placeholder="3 a 20 caracteres"
              required
            />
          </div>
          <div class="form-group">
            <label class="form-label" for="reg-telefono">Teléfono</label>
            <input
              id="reg-telefono"
              name="telefono_usuario"
              type="tel"
              class="form-control"
              minlength="10"
              maxlength="15"
              placeholder="10 a 15 dígitos"
              required
            />
          </div>
        </div>

        <div class="form-group">
          <label class="form-label" for="reg-email">Correo electrónico</label>
          <input
            id="reg-email"
            name="email_usuario"
            type="email"
            class="form-control"
            placeholder="nombre@correo.com"
            required
          />
        </div>

        <div class="form-group">
          <label class="form-label" for="reg-password">Contraseña</label>
          <input
            id="reg-password"
            name="password_usuario"
            type="password"
            class="form-control"
            autocomplete="new-password"
            placeholder="Mínimo 8 caracteres"
            required
          />
          <ul class="password-rules" id="password-rules-list" aria-live="polite">
            <li class="password-rule" data-rule="minLength">
              <span class="password-rule-dot"></span> Mínimo 8 caracteres
            </li>
            <li class="password-rule" data-rule="hasUpper">
              <span class="password-rule-dot"></span> Una mayúscula (A-Z)
            </li>
            <li class="password-rule" data-rule="hasLower">
              <span class="password-rule-dot"></span> Una minúscula (a-z)
            </li>
            <li class="password-rule" data-rule="hasDigit">
              <span class="password-rule-dot"></span> Al menos un número
            </li>
          </ul>
        </div>

        <button type="submit" id="register-submit" class="btn btn-primary btn-lg w-full">
          Crear mi cuenta
        </button>
      </form>
    `;
  }

  function bindLoginEvents() {
    const form = document.getElementById("login-form");
    const submitBtn = document.getElementById("login-submit");

    // Prellenar username si viene de un registro exitoso
    const prefill = sessionStorage.getItem("mascoclinic_prefill_user");
    if (prefill) {
      const input = document.getElementById("login-identifier");
      if (input) input.value = prefill;
      sessionStorage.removeItem("mascoclinic_prefill_user");
    }

    form?.addEventListener("submit", async (e) => {
      e.preventDefault();
      showFormError("");

      const formData = new FormData(form);
      const username = String(formData.get("username") || "").trim();
      const password = String(formData.get("password") || "");

      if (!username || !password) {
        showFormError("Por favor ingresa tu usuario/correo y tu contraseña.");
        return;
      }

      submitBtn.disabled = true;
      submitBtn.textContent = "Ingresando…";

      try {
        const user = await authState.login(username, password);
        showToast(`¡Hola, ${user.nombre_usuario}! Sesión iniciada correctamente.`, "success");
        window.location.hash = authState.getDefaultRoute(user);
      } catch (err) {
        showFormError(err.message);
      } finally {
        submitBtn.disabled = false;
        submitBtn.textContent = "Iniciar sesión";
      }
    });
  }

  function bindRegisterEvents() {
    const form = document.getElementById("register-form");
    const submitBtn = document.getElementById("register-submit");
    const passInput = document.getElementById("reg-password");
    const rulesList = document.getElementById("password-rules-list");

    const updatePasswordIndicators = () => {
      const status = evaluatePasswordRules(passInput?.value || "");
      Object.entries(status).forEach(([ruleKey, passed]) => {
        const item = rulesList?.querySelector(`[data-rule="${ruleKey}"]`);
        if (item) {
          item.classList.toggle("valid", passed);
        }
      });
    };

    passInput?.addEventListener("input", updatePasswordIndicators);

    form?.addEventListener("submit", async (e) => {
      e.preventDefault();
      showFormError("");

      const data = Object.fromEntries(new FormData(form).entries());
      const payload = {
        nombre_usuario: String(data.nombre_usuario || "").trim(),
        apellido_usuario: String(data.apellido_usuario || "").trim(),
        username_usuario: String(data.username_usuario || "").trim(),
        telefono_usuario: String(data.telefono_usuario || "").trim(),
        email_usuario: String(data.email_usuario || "").trim(),
        password_usuario: String(data.password_usuario || ""),
      };

      if (!payload.nombre_usuario || !payload.apellido_usuario) {
        showFormError("Nombre y apellido son obligatorios.");
        return;
      }
      if (!validateUsername(payload.username_usuario)) {
        showFormError("El nombre de usuario debe tener entre 3 y 20 caracteres.");
        return;
      }
      if (!validatePhone(payload.telefono_usuario)) {
        showFormError("El teléfono debe tener entre 10 y 15 caracteres.");
        return;
      }
      if (!validateEmail(payload.email_usuario)) {
        showFormError("Ingresa un correo electrónico válido.");
        return;
      }
      if (!isPasswordStrong(payload.password_usuario)) {
        showFormError(
          "La contraseña debe tener al menos 8 caracteres, una mayúscula, una minúscula y un número."
        );
        return;
      }

      submitBtn.disabled = true;
      submitBtn.textContent = "Creando cuenta…";

      try {
        await authState.register(payload);
        sessionStorage.setItem("mascoclinic_prefill_user", payload.username_usuario);
        showToast(
          `Cuenta creada para ${escapeHtml(payload.nombre_usuario)}. Ahora inicia sesión.`,
          "success"
        );
        window.location.hash = "#/login";
      } catch (err) {
        showFormError(err.message);
      } finally {
        submitBtn.disabled = false;
        submitBtn.textContent = "Crear mi cuenta";
      }
    });
  }

  render();
}
