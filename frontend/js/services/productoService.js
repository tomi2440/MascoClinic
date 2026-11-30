/**
 * Servicio de productos e inventario (/productos).
 */

import { apiRequest } from "../api.js";

export const productoService = {
  listarActivos() {
    return apiRequest("/productos/activos");
  },

  listarTodos() {
    return apiRequest("/productos/");
  },

  obtenerPorId(id) {
    return apiRequest(`/productos/${id}`);
  },

  crear(payload) {
    return apiRequest("/productos/", {
      method: "POST",
      body: payload,
    });
  },

  actualizar(id, payload) {
    return apiRequest(`/productos/${id}`, {
      method: "PATCH",
      body: payload,
    });
  },

  reponer(id, payload) {
    return apiRequest(`/productos/${id}/reponer`, {
      method: "POST",
      body: payload,
    });
  },

  obtenerAlertasStock() {
    return apiRequest("/productos/alertas/stock");
  },

  activar(id) {
    return apiRequest(`/productos/${id}/activar`, {
      method: "PATCH",
    });
  },

  desactivar(id) {
    return apiRequest(`/productos/${id}/desactivar`, {
      method: "PATCH",
    });
  },
};
