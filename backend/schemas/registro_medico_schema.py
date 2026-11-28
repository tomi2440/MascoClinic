from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class RegistroMedicoInicial(BaseModel):
    id_cita: int = Field(..., description="ID de la cita asociada al registro médico")
    peso_mascota: float = Field(..., gt=0, description="Peso de la mascota en kg")
    temperatura_mascota: Optional[float] = Field(
        None, ge=30.0, le=45.0, description="Temperatura corporal en °C"
    )
    frecuencia_cardiaca: Optional[int] = Field(
        None, gt=0, description="Frecuencia cardíaca en latidos por minuto"
    )
    sintomas_mascota: str = Field(
        ..., min_length=1, max_length=255, description="Síntomas de la mascota"
    )
    diagnostico_mascota: str = Field(
        ..., min_length=1, max_length=255, description="Diagnóstico de la mascota"
    )
    tratamiento_mascota: str = Field(
        ..., min_length=1, max_length=255, description="Tratamiento de la mascota"
    )


class RegistroMedicoSalida(BaseModel):
    id_registro_medico: int = Field(..., description="ID del registro médico")
    id_cita: int = Field(..., description="ID de la cita asociada al registro médico")
    peso_mascota: float = Field(..., description="Peso de la mascota en kg")
    temperatura_mascota: Optional[float] = Field(
        None, description="Temperatura corporal en °C"
    )
    frecuencia_cardiaca: Optional[int] = Field(
        None, description="Frecuencia cardíaca en latidos por minuto"
    )
    sintomas_mascota: str = Field(..., description="Síntomas de la mascota")
    diagnostico_mascota: str = Field(..., description="Diagnóstico de la mascota")
    tratamiento_mascota: str = Field(..., description="Tratamiento de la mascota")
    fecha_registro: datetime = Field(..., description="Fecha de creación del registro")
    estado_registro_medico: bool = Field(
        ..., description="Estado del registro médico"
    )

    model_config = ConfigDict(from_attributes=True)


class RegistroMedicoActualizar(BaseModel):
    estado_registro_medico: Optional[bool] = Field(
        None, description="Estado del registro médico (activo/inactivo)"
    )
    peso_mascota: Optional[float] = Field(
        None, gt=0, description="Peso de la mascota en kg"
    )
    temperatura_mascota: Optional[float] = Field(
        None, ge=30.0, le=45.0, description="Temperatura corporal en °C"
    )
    frecuencia_cardiaca: Optional[int] = Field(
        None, gt=0, description="Frecuencia cardíaca en latidos por minuto"
    )
    sintomas_mascota: Optional[str] = Field(
        None, min_length=1, max_length=255, description="Síntomas de la mascota"
    )
    diagnostico_mascota: Optional[str] = Field(
        None, min_length=1, max_length=255, description="Diagnóstico de la mascota"
    )
    tratamiento_mascota: Optional[str] = Field(
        None, min_length=1, max_length=255, description="Tratamiento de la mascota"
    )
