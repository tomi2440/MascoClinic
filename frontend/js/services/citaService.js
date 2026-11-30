/**
 * Servicio de citas y disponibilidad (/citas).
 */

import { apiRequest } from "../api.js";

export const citaService = {
  crear(payload) {
    return apiRequest("/citas/", {
      method: "POST",
      body: payload,
    });
  },

  consultarDisponibilidad(veterinarioId, fecha) {
    const params = new URLSearchParams({
      veterinario_id: String(veterinarioId),
      fecha,
    });
    return apiRequest(`/citas/disponibilidad?${params.toString()}`);
  },

  listarPorDia(fecha) {
    return apiRequest(`/citas/dia/${encodeURIComponent(fecha)}`);
  },

  listarPendientes() {
    return apiRequest("/citas/pendientes");
  },

  listarPorUsuario(usuarioId) {
    return apiRequest(`/citas/usuario/${usuarioId}`);
  },

  listarPorVeterinario(veterinarioId) {
    return apiRequest(`/citas/veterinario/${veterinarioId}`);
  },

  actualizar(citaId, payload) {
    return apiRequest(`/citas/${citaId}`, {
      method: "PATCH",
      body: payload,
    });
  },

  confirmar(citaId) {
    return apiRequest(`/citas/${citaId}/confirmar`, {
      method: "PATCH",
    });
  },

  cancelar(citaId, payload) {
    return apiRequest(`/citas/${citaId}/cancelar`, {
      method: "PATCH",
      body: payload,
    });
  },

  proponerReprogramacion(citaId, payload) {
    return apiRequest(`/citas/${citaId}/proponer-reprogramacion`, {
      method: "PATCH",
      body: payload,
    });
  },

  aceptarReprogramacion(citaId) {
    return apiRequest(`/citas/${citaId}/aceptar-reprogramacion`, {
      method: "PATCH",
    });
  },
};
