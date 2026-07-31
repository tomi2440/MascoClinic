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
