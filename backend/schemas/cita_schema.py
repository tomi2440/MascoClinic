from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field
from backend.enums import EstadoCita


class CitaInicial(BaseModel):
    fecha_hora_cita: datetime = Field(..., description="Fecha y hora de la cita")
    id_mascota: int = Field(..., description="ID de la mascota asociada a la cita")
    id_usuario: int = Field(..., description="ID del usuario que solicita la cita")
    id_veterinario: Optional[int] = Field(
        None, description="ID del veterinario asignado"
    )
    motivo_cita: str = Field(
        ..., min_length=1, max_length=100, description="Motivo de la cita"
    )

    model_config = ConfigDict(from_attributes=True)


class CitaCrear(BaseModel):
    fecha_hora_cita: datetime = Field(..., description="Fecha y hora de la cita")
    id_mascota: int = Field(..., description="ID de la mascota asociada a la cita")
    id_usuario: Optional[int] = Field(
        None, description="ID del cliente (se toma del token si no es Admin)"
    )
    id_veterinario: int = Field(..., description="ID del veterinario asignado")
    motivo_cita: str = Field(
        ..., min_length=1, max_length=100, description="Motivo de la cita"
    )


class CitaActualizar(BaseModel):
    fecha_hora_cita: Optional[datetime] = Field(
        None, description="Fecha y hora de la cita"
    )
    id_mascota: Optional[int] = Field(
        None, description="ID de la mascota asociada a la cita"
    )
    id_veterinario: Optional[int] = Field(
        None, description="ID del veterinario asignado"
    )
    motivo_cita: Optional[str] = Field(
        None, min_length=1, max_length=100, description="Motivo de la cita"
    )


class CitaCancelar(BaseModel):
    motivo_cancelacion: str = Field(
        ..., min_length=3, max_length=255, description="Razón de la cancelación/rechazo"
    )
    fecha_propuesta: Optional[datetime] = Field(
        None, description="Nueva fecha propuesta opcional para reprogramar la cita"
    )


class CitaProponerFecha(BaseModel):
    fecha_propuesta: datetime = Field(
        ..., description="Nueva fecha y hora propuesta para reprogramar"
    )
    motivo_cancelacion: Optional[str] = Field(
        None, min_length=3, max_length=255, description="Motivo opcional del cambio"
    )


class CitaSalida(CitaInicial):
    id_cita: int = Field(..., description="ID de la cita")
    estado_cita: EstadoCita = Field(..., description="Estado de la cita")
    motivo_cancelacion: Optional[str] = Field(
        None, description="Razón de cancelación o rechazo"
    )
    fecha_propuesta: Optional[datetime] = Field(
        None, description="Fecha alternativa propuesta pendiente de aceptación"
    )
    propuesta_por_id: Optional[int] = Field(
        None, description="ID del usuario que propuso la nueva fecha"
    )

    model_config = ConfigDict(from_attributes=True)


class HorarioDisponibleSalida(BaseModel):
    fecha: date = Field(..., description="Fecha consultada")
    id_veterinario: int = Field(..., description="ID del veterinario")
    horarios_disponibles: list[str] = Field(
        ..., description="Bloques horarios disponibles (HH:MM)"
    )
    horarios_ocupados: list[str] = Field(
        ..., description="Bloques horarios ocupados (HH:MM)"
    )
