/**
 * Servicio de autenticación (/auth).
 */

import { apiRequest } from "../api.js";

export const authService = {
  /**
   * Inicia sesión usando OAuth2PasswordRequestForm (application/x-www-form-urlencoded).
   */
  login(username, password) {
    return apiRequest("/auth/login", {
      method: "POST",
      body: { username, password },
      formUrlEncoded: true,
      auth: false,
    });
  },

  /**
   * Registro público de clientes (siempre asigna rol 'cliente' en el backend).
   */
  register(payload) {
    return apiRequest("/auth/registro", {
      method: "POST",
      body: payload,
      auth: false,
    });
  },

  /**
   * Obtiene el perfil del usuario autenticado actual.
   */
  me(options = {}) {
    return apiRequest("/auth/me", options);
  },
};
