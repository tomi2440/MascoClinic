from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class MascotaInicial(BaseModel):
    nombre_mascota: str = Field(
        ..., min_length=1, max_length=50, description="Nombre de la mascota"
    )
    especie_mascota: str = Field(
        ..., min_length=1, max_length=50, description="Especie de la mascota"
    )
    raza_mascota: str = Field(
        ..., min_length=1, max_length=50, description="Raza de la mascota"
    )
    edad_mascota: int = Field(..., ge=0, description="Edad de la mascota en años")
    id_usuario: Optional[int] = Field(
        None, description="ID del usuario propietario (opcional; por defecto el autenticado)"
    )


class MascotaSalida(BaseModel):
    id_mascota: int = Field(..., description="ID de la mascota")
    nombre_mascota: str = Field(..., description="Nombre de la mascota")
    especie_mascota: str = Field(..., description="Especie de la mascota")
    raza_mascota: str = Field(..., description="Raza de la mascota")
    edad_mascota: int = Field(..., ge=0, description="Edad de la mascota en años")
    id_usuario: int = Field(..., description="ID del usuario propietario de la mascota")
    estado_mascota: bool = Field(
        ..., description="Estado de la mascota (activo/inactivo)"
    )

    model_config = ConfigDict(from_attributes=True)


class MascotaActualizar(BaseModel):
    nombre_mascota: Optional[str] = Field(
        None, min_length=1, max_length=50, description="Nombre de la mascota"
    )
    especie_mascota: Optional[str] = Field(
        None, min_length=1, max_length=50, description="Especie de la mascota"
    )
    raza_mascota: Optional[str] = Field(
        None, min_length=1, max_length=50, description="Raza de la mascota"
    )
    edad_mascota: Optional[int] = Field(
        None, ge=0, description="Edad de la mascota en años"
    )
    estado_mascota: Optional[bool] = Field(
        None, description="Estado de la mascota (activo/inactivo)"
    )
