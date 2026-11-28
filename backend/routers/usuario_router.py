from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.seguridad import get_current_user, requerir_roles
from backend.database import get_db
from backend.enums import TipoRol
from backend.models.usuario_model import UsuarioModel
from backend.schemas.usuario_schema import (
    UsuarioActualizar,
    UsuarioCrear,
    UsuarioSalida,
    VeterinarioPublicoSalida,
)
from backend.services.usuario_service import UsuarioService

router = APIRouter(prefix="/usuarios", tags=["Usuarios"])
service = UsuarioService()


@router.post("/", response_model=UsuarioSalida, status_code=status.HTTP_201_CREATED)
async def agregar_usuario(
    schema: UsuarioCrear,
    db: AsyncSession = Depends(get_db),
    _: UsuarioModel = Depends(requerir_roles(TipoRol.ADMIN)),
):
    """
    Crea un usuario con un rol específico (solo Admin).
    """
    return await service.crear_usuario(db, schema)


@router.get("/", response_model=list[UsuarioSalida])
async def listar_usuarios(
    db: AsyncSession = Depends(get_db),
    _: UsuarioModel = Depends(requerir_roles(TipoRol.ADMIN)),
):
    """
    Lista todos los usuarios del sistema (solo Admin).
    """
    return await service.listar_usuarios(db)


@router.get("/veterinarios", response_model=list[VeterinarioPublicoSalida])
async def listar_veterinarios(
    db: AsyncSession = Depends(get_db),
    _: UsuarioModel = Depends(get_current_user),
):
    """
    Lista los veterinarios activos disponibles para agendar citas.
    """
    return await service.listar_veterinarios(db)


@router.get("/email/{email}", response_model=UsuarioSalida)
async def mostrar_usuario_por_email(
    email: str,
    db: AsyncSession = Depends(get_db),
    _: UsuarioModel = Depends(requerir_roles(TipoRol.ADMIN)),
):
    """
    Busca un usuario específico por su email (solo Admin).
    """
    return await service.buscar_por_email(db, email)


@router.get("/username/{username}", response_model=UsuarioSalida)
async def mostrar_usuario_por_username(
    username: str,
    db: AsyncSession = Depends(get_db),
    _: UsuarioModel = Depends(requerir_roles(TipoRol.ADMIN)),
):
    """
    Busca un usuario específico por su username (solo Admin).
    """
    return await service.buscar_por_username(db, username)


@router.get("/{usuario_id}", response_model=UsuarioSalida)
async def mostrar_usuario_por_id(
    usuario_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UsuarioModel = Depends(get_current_user),
):
    """
    Busca un usuario específico por su ID (propio usuario o Admin).
    """
    return await service.buscar_por_id(db, usuario_id, current_user)


@router.patch("/{usuario_id}", response_model=UsuarioSalida)
async def actualizar_usuario(
    usuario_id: int,
    schema: UsuarioActualizar,
    db: AsyncSession = Depends(get_db),
    current_user: UsuarioModel = Depends(get_current_user),
):
    """
    Actualiza de forma parcial los datos de un usuario (propio perfil o Admin).
    """
    return await service.actualizar_usuario(db, usuario_id, schema, current_user)


@router.patch("/{usuario_id}/desactivar", response_model=UsuarioSalida)
async def desactivar_usuario(
    usuario_id: int,
    db: AsyncSession = Depends(get_db),
    _: UsuarioModel = Depends(requerir_roles(TipoRol.ADMIN)),
):
    """
    Realiza un borrado lógico desactivando al usuario (solo Admin).
    """
    return await service.desactivar_usuario(db, usuario_id)


@router.patch("/{usuario_id}/activar", response_model=UsuarioSalida)
async def activar_usuario(
    usuario_id: int,
    db: AsyncSession = Depends(get_db),
    _: UsuarioModel = Depends(requerir_roles(TipoRol.ADMIN)),
):
    """
    Vuelve a activar un usuario previamente desactivado (solo Admin).
    """
    return await service.activar_usuario(db, usuario_id)
