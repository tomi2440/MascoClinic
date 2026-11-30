/**
 * Servicio de usuarios (/usuarios).
 */

import { apiRequest } from "../api.js";

export const usuarioService = {
  listarTodos() {
    return apiRequest("/usuarios/");
  },

  listarVeterinarios() {
    return apiRequest("/usuarios/veterinarios");
  },

  obtenerPorId(id) {
    return apiRequest(`/usuarios/${id}`);
  },

  crear(payload) {
    return apiRequest("/usuarios/", {
      method: "POST",
      body: payload,
    });
  },

  actualizar(id, payload) {
    return apiRequest(`/usuarios/${id}`, {
      method: "PATCH",
      body: payload,
    });
  },

  activar(id) {
    return apiRequest(`/usuarios/${id}/activar`, {
      method: "PATCH",
    });
  },

  desactivar(id) {
    return apiRequest(`/usuarios/${id}/desactivar`, {
      method: "PATCH",
    });
  },
};
