from pydantic import BaseModel, ConfigDict, Field, EmailStr, field_validator
from backend.enums import TipoRol
from typing import Optional

class UsuarioInicial(BaseModel):
    nombre_usuario: str = Field(
        ..., min_length=1, max_length=50, description="Nombre del usuario"
    )
    apellido_usuario: str = Field(
        ..., min_length=1, max_length=50, description="Apellido del usuario"
    )
    telefono_usuario: str = Field(
        ..., min_length=10, max_length=15, description="Número de teléfono del usuario"
    )
    email_usuario: EmailStr = Field(..., description="Correo electrónico del usuario")
    role_id: TipoRol = Field(..., description="ID del rol del usuario")


class UsuarioCrear(UsuarioInicial):
    username_usuario: str = Field(
        ..., min_length=3, max_length=20, description="Nombre de usuario único"
    )
    password_usuario: str = Field(
        ..., min_length=8, max_length=100, description="Contraseña del usuario"
    )

    @field_validator("password_usuario")
    def validate_password(cls, value):
        if not any(char.isdigit() for char in value):
            raise ValueError("La contraseña debe contener al menos un número.")
        if not any(char.isupper() for char in value):
            raise ValueError(
                "La contraseña debe contener al menos una letra mayúscula."
            )
        if not any(char.islower() for char in value):
            raise ValueError(
                "La contraseña debe contener al menos una letra minúscula."
            )
        return value


class UsuarioSalida(UsuarioInicial):
    id_usuario: int = Field(..., description="ID del usuario")
    username_ususario: str = Field(..., description="Nombre de usuario único")
    estado_usuario: bool = Field(
        ..., description="Estado del usuario (activo/inactivo)"
    )

    model_config = ConfigDict(from_attributes=True)

class UsuarioActualizar(BaseModel):
    estado_usuario: Optional[bool] = Field(None, description="Estado del usuario (activo/inactivo)")
    nombre_usuario: Optional[str] = Field(None, min_length=1, max_length=50, description="Nombre del usuario")
    apellido_usuario: Optional[str] = Field(None, min_length=1, max_length=50, description="Apellido del usuario")
    telefono_usuario: Optional[str] = Field(None, min_length=8, max_length=15, description="Número de teléfono del usuario")
    gmail_usuario: Optional[EmailStr] = Field(None, description="Correo electrónico del usuario")
    username_usuario: Optional[str] = Field(None, min_length=3, max_length=20, description="Nombre de usuario único")
