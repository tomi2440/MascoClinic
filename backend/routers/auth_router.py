from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.seguridad import crear_access_token, get_current_user
from backend.database import get_db
from backend.models.usuario_model import UsuarioModel
from backend.schemas.auth_schema import TokenSalida
from backend.schemas.usuario_schema import UsuarioRegistro, UsuarioSalida
from backend.services.usuario_service import UsuarioService

router = APIRouter(prefix="/auth", tags=["Autenticación"])
service = UsuarioService()


@router.post(
    "/registro",
    response_model=UsuarioSalida,
    status_code=status.HTTP_201_CREATED,
)
async def registrar_cliente(
    schema: UsuarioRegistro, db: AsyncSession = Depends(get_db)
):
    """
    Registro público de nuevos clientes. Siempre asigna el rol 'cliente'.
    """
    return await service.registrar_cliente(db, schema)


@router.post("/login", response_model=TokenSalida)
async def iniciar_sesion(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
):
    """
    Autentica al usuario por username o email y devuelve un token JWT.
    """
    usuario = await service.autenticar_usuario(
        db, form_data.username, form_data.password
    )
    token = crear_access_token(
        data={"sub": str(usuario.id_usuario), "role": usuario.role_id.value}
    )
    return TokenSalida(access_token=token, usuario=usuario)


@router.get("/me", response_model=UsuarioSalida)
async def obtener_perfil_actual(
    current_user: UsuarioModel = Depends(get_current_user),
):
    """
    Devuelve la información del usuario autenticado actualmente.
    """
    return current_user
