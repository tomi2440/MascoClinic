from enum import Enum


class EstadoCita(str, Enum):
    PENDIENTE = "pendiente"
    CONFIRMADA = "confirmada"
    COMPLETADA = "completada"
    CANCELADA = "cancelada"


class TipoRol(str, Enum):
    ADMIN = "admin"
    CLIENTE = "cliente"
    VETERINARIO = "veterinario"
    FINANZAS = "finanzas"


class TipoMovimiento(str, Enum):
    ENTRADA = "entrada"
    SALIDA = "salida"
    ANULACION = "anulacion"


class TipoNotificacion(str, Enum):
    CITA_PENDIENTE = "cita_pendiente"
    CITA_CONFIRMADA = "cita_confirmada"
    CITA_CANCELADA = "cita_cancelada"
    CITA_REPROGRAMACION = "cita_reprogramacion"
    RECORDATORIO_CITA = "recordatorio_cita"
    STOCK_BAJO = "stock_bajo"
    STOCK_AGOTADO = "stock_agotado"
