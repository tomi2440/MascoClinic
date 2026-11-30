/**
 * Servicio de notificaciones internas (/notificaciones).
 */

import { apiRequest } from "../api.js";

export const notificacionService = {
  listar() {
    return apiRequest("/notificaciones/");
  },

  marcarLeida(idNotificacion) {
    return apiRequest(`/notificaciones/${idNotificacion}/leer`, {
      method: "PATCH",
    });
  },

  marcarTodasLeidas() {
    return apiRequest("/notificaciones/leer-todas", {
      method: "PATCH",
    });
  },
};
