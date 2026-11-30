/**
 * Enrutador SPA por hash con guardas de autenticación y autorización por rol.
 */

import { authState } from "./auth.js";
import { closeModal } from "./components/modal.js";
import { cleanupAppShell, renderAppShell } from "./components/navbar.js";
import { notificationsController } from "./components/notifications.js";
import { showToast } from "./components/toast.js";
import { ROLES } from "./config.js";
import { renderAdminUsuariosView } from "./views/admin/usuariosView.js";
import { renderAuthView } from "./views/authView.js";
import { renderClienteCitasView } from "./views/cliente/citasView.js";
import { renderClienteHistorialView } from "./views/cliente/historialView.js";
import { renderMascotasView } from "./views/cliente/mascotasView.js";
import { renderTiendaView } from "./views/cliente/tiendaView.js";
import { renderFinanzasDashboardView } from "./views/finanzas/dashboardView.js";
import { renderInventarioView } from "./views/finanzas/inventarioView.js";
import { renderNotificacionesView } from "./views/notificacionesView.js";
import { renderPerfilView } from "./views/perfilView.js";
import { renderVeterinarioAgendaView } from "./views/veterinario/agendaView.js";
import { renderVeterinarioPacientesView } from "./views/veterinario/pacientesView.js";

const ALL_ROLES = [
  ROLES.CLIENTE,
  ROLES.VETERINARIO,
  ROLES.FINANZAS,
  ROLES.ADMIN,
];

const ROUTES = {
  "#/login": {
    public: true,
    title: "Iniciar sesión",
    render: () => renderAuthView("login"),
  },
  "#/registro": {
    public: true,
    title: "Crear cuenta cliente",
    render: () => renderAuthView("register"),
  },
  "#/cliente/mascotas": {
    roles: [ROLES.CLIENTE, ROLES.ADMIN],
    title: "Mis Mascotas",
    render: (main) => renderMascotasView(main),
  },
  "#/cliente/citas": {
    roles: [ROLES.CLIENTE, ROLES.ADMIN],
    title: "Calendario y Citas",
    render: (main) => renderClienteCitasView(main),
  },
  "#/cliente/historial": {
    roles: [ROLES.CLIENTE, ROLES.ADMIN],
    title: "Historial Médico",
    render: (main, params) => renderClienteHistorialView(main, params),
  },
  "#/cliente/tienda": {
    roles: [ROLES.CLIENTE, ROLES.ADMIN],
    title: "Tienda y Compras",
    render: (main) => renderTiendaView(main),
  },
  "#/veterinario/agenda": {
    roles: [ROLES.VETERINARIO, ROLES.ADMIN],
    title: "Agenda y Calendario",
    render: (main) => renderVeterinarioAgendaView(main),
  },
  "#/veterinario/pacientes": {
    roles: [ROLES.VETERINARIO, ROLES.ADMIN],
    title: "Pacientes e Historial",
    render: (main, params) => renderVeterinarioPacientesView(main, params),
  },
  "#/finanzas/dashboard": {
    roles: [ROLES.FINANZAS, ROLES.ADMIN],
    title: "Dashboard Financiero",
    render: (main) => renderFinanzasDashboardView(main),
  },
  "#/finanzas/inventario": {
    roles: [ROLES.FINANZAS, ROLES.ADMIN],
    title: "Inventario y Stock",
    render: (main) => renderInventarioView(main),
  },
  "#/admin/usuarios": {
    roles: [ROLES.ADMIN],
    title: "Usuarios y Roles",
    render: (main) => renderAdminUsuariosView(main),
  },
  "#/notificaciones": {
    roles: ALL_ROLES,
    title: "Notificaciones",
    render: (main) => renderNotificacionesView(main),
  },
  "#/perfil": {
    roles: ALL_ROLES,
    title: "Mi Perfil",
    render: (main) => renderPerfilView(main),
  },
};

function parseHash() {
  const raw = window.location.hash || "#/login";
  const [path, queryString = ""] = raw.split("?");
  return {
    path: path || "#/login",
    params: new URLSearchParams(queryString),
  };
}

let navigationToken = 0;

function handleLogout() {
  cleanupAppShell();
  notificationsController.reset();
  authState.logout();
  showToast("Has cerrado sesión correctamente.", "info");
  window.location.hash = "#/login";
}

export async function navigateCurrentHash() {
  const token = ++navigationToken;
  closeModal({ restoreFocus: false });

  const { path, params } = parseHash();
  const route = ROUTES[path];
  const isAuthenticated = authState.isAuthenticated();
  const user = authState.getUser();

  if (!isAuthenticated) {
    cleanupAppShell();
    notificationsController.reset();
    if (!route || !route.public) {
      if (window.location.hash !== "#/login") {
        window.location.hash = "#/login";
        return;
      }
      document.title = "MascoClinic — Iniciar sesión";
      renderAuthView("login");
      return;
    }
    document.title = `MascoClinic — ${route.title}`;
    route.render();
    return;
  }

  // Usuario autenticado intentando entrar a login/registro o ruta inexistente
  if (!route || route.public) {
    window.location.hash = authState.getDefaultRoute(user);
    return;
  }

  // Verificación de rol
  if (route.roles && !route.roles.includes(user.role_id)) {
    showToast("No tienes permisos para acceder a esa sección.", "warning");
    window.location.hash = authState.getDefaultRoute(user);
    return;
  }

  document.title = `MascoClinic — ${route.title}`;
  const mainContainer = renderAppShell({
    user,
    currentRoute: path,
    pageTitle: route.title,
    onLogout: handleLogout,
  });

  if (token !== navigationToken) return;
  await route.render(mainContainer, params);
  if (token !== navigationToken) return;
}

export function initRouter() {
  const skipLink = document.querySelector(".skip-link");
  if (skipLink && !skipLink.dataset.skipBound) {
    skipLink.dataset.skipBound = "1";
    skipLink.addEventListener("click", (e) => {
      e.preventDefault();
      const main = document.getElementById("main-content");
      if (main) {
        main.focus();
        main.scrollIntoView({ block: "start" });
      }
    });
  }

  window.addEventListener("hashchange", () => {
    navigateCurrentHash();
  });
  navigateCurrentHash();
}
