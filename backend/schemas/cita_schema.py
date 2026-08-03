from typing import Optional
from pydantic import BaseModel, ConfigDict, Field
from backend.enums import EstadoCita
from datetime import datetime


class CitaInicial(BaseModel):
    fecha_hora_cita: datetime = Field(..., description="Fecha y hora de la cita")
    id_mascota: int = Field(..., description="ID de la mascota asociada a la cita")
    id_usuario: int = Field(..., description="ID del usuario que solicita la cita")
    id_veterinario: Optional[int] = Field(
        None, description="ID del veterinario asignado"
    )

    model_config = ConfigDict(from_attributes=True)


class CitaCrear(CitaInicial):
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
    id_usuario: Optional[int] = Field(
        None, description="ID del usuario que solicita la cita"
    )
    id_veterinario: Optional[int] = Field(
        None, description="ID del veterinario asignado"
    )
    motivo_cita: Optional[str] = Field(
        None, min_length=1, max_length=100, description="Motivo de la cita"
    )
    estado_cita: Optional[EstadoCita] = Field(
        None,
        description="Estado de la cita (pendiente, confirmada, cancelada, completad a)",
    )


class CitaSalida(CitaInicial):
    id_cita: int = Field(..., description="ID de la cita")
    estado_cita: EstadoCita = Field(..., description="Estado de la cita")

    model_config = ConfigDict(from_attributes=True)
