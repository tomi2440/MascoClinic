/**
 * Gestión centralizada de sesión, usuario autenticado y redirección por rol.
 */

import { ROLE_DEFAULT_ROUTE, STORAGE_KEYS } from "./config.js";
import { authService } from "./services/authService.js";

let currentUser = null;
const listeners = new Set();

function loadCachedUser() {
  try {
    const raw = localStorage.getItem(STORAGE_KEYS.USER);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

function saveSession(token, user) {
  if (token) {
    localStorage.setItem(STORAGE_KEYS.TOKEN, token);
  }
  if (user) {
    currentUser = user;
    localStorage.setItem(STORAGE_KEYS.USER, JSON.stringify(user));
  }
  notify();
}

function clearSession() {
  currentUser = null;
  localStorage.removeItem(STORAGE_KEYS.TOKEN);
  localStorage.removeItem(STORAGE_KEYS.USER);
  notify();
}

function notify() {
  listeners.forEach((fn) => fn(currentUser));
}

export const authState = {
  subscribe(listener) {
    listeners.add(listener);
    return () => listeners.delete(listener);
  },

  getToken() {
    return localStorage.getItem(STORAGE_KEYS.TOKEN);
  },

  getUser() {
    if (!currentUser) {
      currentUser = loadCachedUser();
    }
    return currentUser;
  },

  isAuthenticated() {
    return Boolean(this.getToken() && this.getUser());
  },

  getDefaultRoute(user = this.getUser()) {
    if (!user) return "#/login";
    return ROLE_DEFAULT_ROUTE[user.role_id] || "#/login";
  },

  setUser(user) {
    saveSession(null, user);
  },

  /**
   * Valida el token almacenado consultando /auth/me al iniciar la aplicación.
   */
  async bootstrap() {
    const token = this.getToken();
    if (!token) {
      clearSession();
      return null;
    }
    try {
      const user = await authService.me({ suppressUnauthorizedHandler: true });
      saveSession(token, user);
      return user;
    } catch (err) {
      if (err?.status === 401 || err?.status === 403) {
        clearSession();
        return null;
      }
      // Ante error de red (status === 0) o del servidor (>= 500), conservar la sesión cacheada
      return this.getUser();
    }
  },

  async login(usernameOrEmail, password) {
    const data = await authService.login(usernameOrEmail, password);
    saveSession(data.access_token, data.usuario);
    return data.usuario;
  },

  async register(payload) {
    return authService.register(payload);
  },

  logout() {
    clearSession();
  },
};
