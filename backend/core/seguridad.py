from datetime import datetime, timedelta, timezone
from typing import Callable
import jwt
from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from passlib.context import CryptContext
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.errores import ForbiddenError, UnauthorizedError
from backend.database import get_db, settings
from backend.enums import TipoRol
from backend.models.usuario_model import UsuarioModel

# Configuramos Argon2 como algoritmo seguro de hash para contraseñas
pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

_FALLBACK_DEV_SECRET = "mascoclinic-dev-secret-key-no-usar-en-produccion-32b"


def _obtener_clave_jwt() -> str:
    return settings.jwt_secret_key or _FALLBACK_DEV_SECRET


def obtener_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def verificar_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def crear_access_token(
    data: dict, expires_delta: timedelta | None = None
) -> str:
    to_encode = data.copy()
    ahora = datetime.now(timezone.utc)
    expira = ahora + (
        expires_delta or timedelta(minutes=settings.jwt_expire_minutes)
    )
    to_encode.update({"iat": ahora, "exp": expira})
    return jwt.encode(
        to_encode, _obtener_clave_jwt(), algorithm=settings.jwt_algorithm
    )


def decodificar_access_token(token: str) -> dict:
    try:
        return jwt.decode(
            token, _obtener_clave_jwt(), algorithms=[settings.jwt_algorithm]
        )
    except jwt.ExpiredSignatureError:
        raise UnauthorizedError("La sesión ha expirado. Inicia sesión nuevamente.")
    except jwt.InvalidTokenError:
        raise UnauthorizedError("Token de autenticación inválido.")


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> UsuarioModel:
    payload = decodificar_access_token(token)
    sub = payload.get("sub")
    if sub is None:
        raise UnauthorizedError("Token inválido: sujeto no encontrado.")
    try:
        usuario_id = int(sub)
    except (TypeError, ValueError):
        raise UnauthorizedError("Token inválido: identificador corrupto.")

    usuario = await db.get(UsuarioModel, usuario_id)
    if not usuario or not usuario.estado_usuario:
        raise UnauthorizedError("Usuario no encontrado o inactivo.")
    return usuario


def requerir_roles(*roles: TipoRol) -> Callable:
    async def verificar_rol(
        current_user: UsuarioModel = Depends(get_current_user),
    ) -> UsuarioModel:
        if current_user.role_id not in roles:
            raise ForbiddenError(
                "No tienes permisos suficientes para realizar esta acción."
            )
        return current_user

    return verificar_rol
