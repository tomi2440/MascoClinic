/**
 * Servicio de registros médicos y biométricos (/registros).
 */

import { apiRequest } from "../api.js";

export const registroService = {
  crear(payload) {
    return apiRequest("/registros/", {
      method: "POST",
      body: payload,
    });
  },

  obtenerPorCita(idCita) {
    return apiRequest(`/registros/cita/${idCita}`);
  },

  obtenerHistorialMascota(idMascota) {
    return apiRequest(`/registros/mascota/${idMascota}`);
  },

  actualizar(idRegistro, payload) {
    return apiRequest(`/registros/${idRegistro}`, {
      method: "PATCH",
      body: payload,
    });
  },
};
