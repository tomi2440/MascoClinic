from pydantic import BaseModel, Field
from backend.schemas.usuario_schema import UsuarioSalida


class TokenSalida(BaseModel):
    access_token: str = Field(..., description="Token JWT de acceso")
    token_type: str = Field(default="bearer", description="Tipo de token")
    usuario: UsuarioSalida = Field(..., description="Datos del usuario autenticado")
