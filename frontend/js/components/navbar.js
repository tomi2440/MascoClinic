/**
 * Shell autenticado: Sidebar responsive por rol + Topbar + Campana de notificaciones + Logout.
 */

import { authState } from "../auth.js";
import { ROLE_LABELS, ROLES } from "../config.js";
import { escapeHtml, getInitials } from "../utils/format.js";
import { icons } from "./icons.js";
import { notificationsController } from "./notifications.js";

let unsubscribeAuth = null;

export function cleanupAppShell() {
  if (unsubscribeAuth) {
    unsubscribeAuth();
    unsubscribeAuth = null;
  }
}

function getMenuSectionsForRole(role) {
  if (role === ROLES.CLIENTE) {
    return [
      {
        label: "Mi Cuenta",
        items: [
          { route: "#/cliente/mascotas", label: "Mis Mascotas", icon: icons.paw },
          { route: "#/cliente/citas", label: "Calendario y Citas", icon: icons.calendar },
          { route: "#/cliente/historial", label: "Historial Médico", icon: icons.clipboard },
          { route: "#/cliente/tienda", label: "Tienda y Compras", icon: icons.shop },
        ],
      },
      {
        label: "General",
        items: [
          { route: "#/notificaciones", label: "Notificaciones", icon: icons.bell },
          { route: "#/perfil", label: "Mi Perfil", icon: icons.user },
        ],
      },
    ];
  }

  if (role === ROLES.VETERINARIO) {
    return [
      {
        label: "Clínica Veterinaria",
        items: [
          { route: "#/veterinario/agenda", label: "Agenda y Calendario", icon: icons.calendar },
          { route: "#/veterinario/pacientes", label: "Pacientes e Historial", icon: icons.heart },
        ],
      },
      {
        label: "General",
        items: [
          { route: "#/notificaciones", label: "Notificaciones", icon: icons.bell },
          { route: "#/perfil", label: "Mi Perfil", icon: icons.user },
        ],
      },
    ];
  }

  if (role === ROLES.FINANZAS) {
    return [
      {
        label: "Gestión Financiera",
        items: [
          { route: "#/finanzas/dashboard", label: "Dashboard Financiero", icon: icons.chart },
          { route: "#/finanzas/inventario", label: "Inventario y Stock", icon: icons.box },
        ],
      },
      {
        label: "General",
        items: [
          { route: "#/notificaciones", label: "Notificaciones", icon: icons.bell },
          { route: "#/perfil", label: "Mi Perfil", icon: icons.user },
        ],
      },
    ];
  }

  // Administrador: acceso completo a todos los módulos
  return [
    {
      label: "Administración",
      items: [
        { route: "#/admin/usuarios", label: "Usuarios y Roles", icon: icons.users },
      ],
    },
    {
      label: "Módulo Clínico",
      items: [
        { route: "#/veterinario/agenda", label: "Agenda y Citas", icon: icons.calendar },
        { route: "#/veterinario/pacientes", label: "Pacientes e Historial", icon: icons.heart },
        { route: "#/cliente/mascotas", label: "Mis Mascotas", icon: icons.paw },
      ],
    },
    {
      label: "Finanzas y Tienda",
      items: [
        { route: "#/finanzas/dashboard", label: "Dashboard Financiero", icon: icons.chart },
        { route: "#/finanzas/inventario", label: "Inventario y Stock", icon: icons.box },
        { route: "#/cliente/tienda", label: "Tienda y Compras", icon: icons.shop },
      ],
    },
    {
      label: "General",
      items: [
        { route: "#/notificaciones", label: "Notificaciones", icon: icons.bell },
        { route: "#/perfil", label: "Mi Perfil", icon: icons.user },
      ],
    },
  ];
}

export function renderAppShell({ user, currentRoute, pageTitle, onLogout }) {
  cleanupAppShell();

  const sections = getMenuSectionsForRole(user.role_id);
  const fullName = `${user.nombre_usuario} ${user.apellido_usuario}`.trim();
  const initials = getInitials(user.nombre_usuario, user.apellido_usuario);
  const roleLabel = ROLE_LABELS[user.role_id] || user.role_id;

  const navHtml = sections
    .map(
      (section) => `
      <div class="nav-section-label">${escapeHtml(section.label)}</div>
      ${section.items
        .map(
          (item) => `
        <a
          href="${item.route}"
          class="nav-link ${currentRoute === item.route ? "active" : ""}"
          aria-current="${currentRoute === item.route ? "page" : "false"}"
        >
          ${item.icon}
          <span>${escapeHtml(item.label)}</span>
        </a>
      `
        )
        .join("")}
    `
    )
    .join("");

  const app = document.getElementById("app");
  app.innerHTML = `
    <div class="app-shell">
      <div class="sidebar-backdrop" id="sidebar-backdrop"></div>
      <aside class="sidebar" id="app-sidebar" aria-label="Menú principal">
        <div class="sidebar-brand">
          <span class="brand-logo">${icons.paw}</span>
          <div>
            <div class="brand-title">MascoClinic</div>
            <div class="brand-subtitle">Panel ${escapeHtml(roleLabel)}</div>
          </div>
        </div>
        <nav class="sidebar-nav">${navHtml}</nav>
        <div class="sidebar-footer">
          <button type="button" id="logout-btn" class="btn btn-secondary w-full">
            ${icons.logout}
            <span>Cerrar sesión</span>
          </button>
        </div>
      </aside>

      <div class="main-wrapper">
        <header class="topbar">
          <div class="topbar-left">
            <button
              type="button"
              id="menu-toggle-btn"
              class="menu-toggle"
              aria-label="Abrir menú de navegación"
              aria-expanded="false"
            >
              ${icons.menu}
            </button>
            <h1 class="topbar-page-title">${escapeHtml(pageTitle)}</h1>
          </div>

          <div class="topbar-right">
            <div class="notif-wrapper" id="notif-wrapper">
              <button
                type="button"
                id="notif-toggle-btn"
                class="btn-icon"
                aria-label="Notificaciones"
                aria-haspopup="true"
                aria-expanded="false"
              >
                ${icons.bell}
                <span id="notif-unread-badge" class="notif-badge hidden">0</span>
              </button>
              <div id="notif-dropdown" class="notif-dropdown hidden" role="menu"></div>
            </div>

            <a href="#/perfil" class="user-chip" title="Ir a mi perfil">
              <span class="user-avatar" aria-hidden="true">${escapeHtml(initials)}</span>
              <span class="user-meta">
                <span class="user-name">${escapeHtml(fullName)}</span>
                <span class="user-role">${escapeHtml(roleLabel)}</span>
              </span>
            </a>
          </div>
        </header>

        <main id="main-content" class="main-content" tabindex="-1"></main>
      </div>
    </div>
  `;

  // Menú móvil
  const sidebar = document.getElementById("app-sidebar");
  const backdrop = document.getElementById("sidebar-backdrop");
  const toggleBtn = document.getElementById("menu-toggle-btn");

  const closeMenu = () => {
    sidebar?.classList.remove("open");
    backdrop?.classList.remove("open");
    toggleBtn?.setAttribute("aria-expanded", "false");
  };

  toggleBtn?.addEventListener("click", () => {
    const isOpen = sidebar.classList.toggle("open");
    backdrop.classList.toggle("open", isOpen);
    toggleBtn.setAttribute("aria-expanded", String(isOpen));
  });

  backdrop?.addEventListener("click", closeMenu);
  sidebar?.querySelectorAll(".nav-link").forEach((link) => {
    link.addEventListener("click", closeMenu);
  });

  document.getElementById("logout-btn")?.addEventListener("click", onLogout);
  notificationsController.mountTopbarControls();

  unsubscribeAuth = authState.subscribe((updatedUser) => {
    if (!updatedUser) return;
    const chip = document.querySelector(".user-chip");
    if (!chip) return;
    const avatarEl = chip.querySelector(".user-avatar");
    const nameEl = chip.querySelector(".user-name");
    const roleEl = chip.querySelector(".user-role");
    const updatedName = `${updatedUser.nombre_usuario} ${updatedUser.apellido_usuario}`.trim();
    const updatedInitials = getInitials(updatedUser.nombre_usuario, updatedUser.apellido_usuario);
    const updatedRole = ROLE_LABELS[updatedUser.role_id] || updatedUser.role_id;
    if (avatarEl) avatarEl.textContent = updatedInitials;
    if (nameEl) nameEl.textContent = updatedName;
    if (roleEl) roleEl.textContent = updatedRole;
  });

  return document.getElementById("main-content");
}
