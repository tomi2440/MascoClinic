from typing import Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from backend.enums import TipoRol


def _validar_complejidad_password(value: str) -> str:
    if not any(char.isdigit() for char in value):
        raise ValueError("La contraseña debe contener al menos un número.")
    if not any(char.isupper() for char in value):
        raise ValueError("La contraseña debe contener al menos una letra mayúscula.")
    if not any(char.islower() for char in value):
        raise ValueError("La contraseña debe contener al menos una letra minúscula.")
    return value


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
    role_id: TipoRol = Field(..., description="Rol del usuario")


class UsuarioRegistro(BaseModel):
    """Esquema para el registro público de clientes (no permite elegir rol)."""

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
    username_usuario: str = Field(
        ..., min_length=3, max_length=20, description="Nombre de usuario único"
    )
    password_usuario: str = Field(
        ..., min_length=8, max_length=100, description="Contraseña del usuario"
    )

    @field_validator("password_usuario")
    @classmethod
    def validate_password(cls, value: str) -> str:
        return _validar_complejidad_password(value)


class UsuarioCrear(UsuarioInicial):
    """Esquema para creación de usuarios con rol explícito (uso de Admin)."""

    username_usuario: str = Field(
        ..., min_length=3, max_length=20, description="Nombre de usuario único"
    )
    password_usuario: str = Field(
        ..., min_length=8, max_length=100, description="Contraseña del usuario"
    )

    @field_validator("password_usuario")
    @classmethod
    def validate_password(cls, value: str) -> str:
        return _validar_complejidad_password(value)


class UsuarioSalida(BaseModel):
    id_usuario: int = Field(..., description="ID del usuario")
    username_usuario: str = Field(..., description="Nombre de usuario único")
    nombre_usuario: str = Field(..., description="Nombre del usuario")
    apellido_usuario: str = Field(..., description="Apellido del usuario")
    telefono_usuario: str = Field(..., description="Número de teléfono del usuario")
    email_usuario: str = Field(..., description="Correo electrónico del usuario")
    role_id: TipoRol = Field(..., description="Rol del usuario")
    estado_usuario: bool = Field(
        ..., description="Estado del usuario (activo/inactivo)"
    )

    model_config = ConfigDict(from_attributes=True)


class VeterinarioPublicoSalida(BaseModel):
    id_usuario: int = Field(..., description="ID del veterinario")
    nombre_usuario: str = Field(..., description="Nombre del veterinario")
    apellido_usuario: str = Field(..., description="Apellido del veterinario")
    role_id: TipoRol = Field(..., description="Rol del usuario")

    model_config = ConfigDict(from_attributes=True)


class UsuarioActualizar(BaseModel):
    estado_usuario: Optional[bool] = Field(
        None, description="Estado del usuario (activo/inactivo)"
    )
    nombre_usuario: Optional[str] = Field(
        None, min_length=1, max_length=50, description="Nombre del usuario"
    )
    apellido_usuario: Optional[str] = Field(
        None, min_length=1, max_length=50, description="Apellido del usuario"
    )
    telefono_usuario: Optional[str] = Field(
        None, min_length=10, max_length=15, description="Número de teléfono del usuario"
    )
    email_usuario: Optional[EmailStr] = Field(
        None, description="Correo electrónico del usuario"
    )
    username_usuario: Optional[str] = Field(
        None, min_length=3, max_length=20, description="Nombre de usuario único"
    )
