from pydantic import BaseModel, ConfigDict, Field


class RegistroMedicoInicial(BaseModel):
    id_cita: int = Field(..., description="ID de la cita asociada al registro médico")
    peso_mascota: float = Field(..., description="Peso de la mascota en kg")
    sintomas_mascota: str = Field(..., description="Sintomas de la mascota")
    diagnostico_mascota: str = Field(..., description="Diagnostico de la mascota")
    tratamiento_mascota: str = Field(..., description="Tratamiento de la mascota")


class RegistroMedicoSalida(RegistroMedicoInicial):
    id_registro_medico: int = Field(..., description="ID del registro médico")
    estado_registro_medico: bool = Field(..., description="Estado del registro médico")

    model_config = ConfigDict(from_attributes=True)
