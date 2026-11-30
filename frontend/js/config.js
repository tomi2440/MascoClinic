/**
 * Configuración global y catálogos de etiquetas del frontend de MascoClinic.
 */

export const API_BASE_URL =
  (typeof window !== "undefined" && window.__API_BASE_URL__) ||
  "http://127.0.0.1:8000";

export const STORAGE_KEYS = {
  TOKEN: "mascoclinic_access_token",
  USER: "mascoclinic_user",
  INACTIVE_PETS_PREFIX: "mascoclinic_inactive_pets_",
  CART_PREFIX: "mascoclinic_cart_",
};

export const ROLES = {
  CLIENTE: "cliente",
  VETERINARIO: "veterinario",
  FINANZAS: "finanzas",
  ADMIN: "admin",
};

export const ROLE_LABELS = {
  cliente: "Cliente",
  veterinario: "Veterinario",
  finanzas: "Finanzas",
  admin: "Administrador",
};

export const ROLE_DEFAULT_ROUTE = {
  cliente: "#/cliente/mascotas",
  veterinario: "#/veterinario/agenda",
  finanzas: "#/finanzas/dashboard",
  admin: "#/admin/usuarios",
};

export const ESTADO_CITA_LABELS = {
  pendiente: "Pendiente",
  confirmada: "Confirmada",
  completada: "Completada",
  cancelada: "Cancelada",
};

export const TIPO_MOVIMIENTO_LABELS = {
  entrada: "Entrada",
  salida: "Salida",
  anulacion: "Anulación",
};

export const TIPO_NOTIFICACION_LABELS = {
  cita_pendiente: "Nueva cita pendiente",
  cita_confirmada: "Cita confirmada",
  cita_cancelada: "Cita cancelada",
  cita_reprogramacion: "Propuesta de reprogramación",
  recordatorio_cita: "Recordatorio de cita",
  stock_bajo: "Stock bajo",
  stock_agotado: "Producto agotado",
};
