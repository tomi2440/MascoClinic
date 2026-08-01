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
    id_usuario: int = Field(..., description="ID del usuario propietario de la mascota")


class MascotaSalida(MascotaInicial):
    id_mascota: int = Field(..., description="ID de la mascota")

    model_config = ConfigDict(from_attributes=True)
