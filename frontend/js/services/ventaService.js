/**
 * Servicio de ventas y finanzas (/ventas).
 */

import { apiRequest } from "../api.js";

export const ventaService = {
  crear(payload) {
    return apiRequest("/ventas/", {
      method: "POST",
      body: payload,
    });
  },

  listarPorUsuario(usuarioId) {
    return apiRequest(`/ventas/usuario/${usuarioId}`);
  },

  obtenerPorId(ventaId) {
    return apiRequest(`/ventas/${ventaId}`);
  },

  anular(ventaId) {
    return apiRequest(`/ventas/${ventaId}/anular`, {
      method: "PATCH",
    });
  },

  obtenerResumenFinanciero() {
    return apiRequest("/ventas/finanzas/resumen");
  },

  obtenerMovimientos() {
    return apiRequest("/ventas/finanzas/movimientos");
  },
};
