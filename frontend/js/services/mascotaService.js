/**
 * Servicio de mascotas (/mascotas).
 */

import { apiRequest } from "../api.js";

export const mascotaService = {
  listar(usuarioId = null) {
    const query = usuarioId !== null && usuarioId !== "" ? `?usuario_id=${encodeURIComponent(usuarioId)}` : "";
    return apiRequest(`/mascotas/${query}`);
  },

  obtenerPorId(id) {
    return apiRequest(`/mascotas/${id}`);
  },

  crear(payload) {
    return apiRequest("/mascotas/", {
      method: "POST",
      body: payload,
    });
  },

  actualizar(id, payload) {
    return apiRequest(`/mascotas/${id}`, {
      method: "PATCH",
      body: payload,
    });
  },

  activar(id) {
    return apiRequest(`/mascotas/${id}/activar`, {
      method: "PATCH",
    });
  },

  desactivar(id) {
    return apiRequest(`/mascotas/${id}/desactivar`, {
      method: "PATCH",
    });
  },
};
