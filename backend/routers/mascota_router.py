from typing import Optional
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.seguridad import get_current_user, requerir_roles
from backend.database import get_db
from backend.enums import TipoRol
from backend.models.usuario_model import UsuarioModel
from backend.schemas.mascota_schema import (
    MascotaActualizar,
    MascotaInicial,
    MascotaSalida,
)
from backend.services.mascota_service import MascotaService

router = APIRouter(prefix="/mascotas", tags=["Mascotas"])
service = MascotaService()


@router.post("/", response_model=MascotaSalida, status_code=status.HTTP_201_CREATED)
async def agregar_mascota(
    schema: MascotaInicial,
    db: AsyncSession = Depends(get_db),
    current_user: UsuarioModel = Depends(
        requerir_roles(TipoRol.CLIENTE, TipoRol.ADMIN)
    ),
):
    """
    Registra una nueva mascota asociada al usuario autenticado (o al indicado si es Admin).
    """
    return await service.crear_mascota(db, schema, current_user)


@router.get("/", response_model=list[MascotaSalida])
async def listar_mascotas(
    usuario_id: Optional[int] = None,
    db: AsyncSession = Depends(get_db),
    current_user: UsuarioModel = Depends(get_current_user),
):
    """
    Lista todas las mascotas activas de un usuario (por defecto el usuario autenticado).
    """
    objetivo_id = usuario_id if usuario_id is not None else current_user.id_usuario
    return await service.listar_mascotas_por_usuario(db, objetivo_id, current_user)


@router.get("/{mascota_id}", response_model=MascotaSalida)
async def obtener_mascota(
    mascota_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UsuarioModel = Depends(get_current_user),
):
    """
    Obtiene el perfil de una mascota (propietario, Veterinario o Admin).
    """
    return await service.obtener_mascota_por_id(db, mascota_id, current_user)


@router.patch("/{mascota_id}", response_model=MascotaSalida)
async def actualizar_mascota(
    mascota_id: int,
    schema: MascotaActualizar,
    db: AsyncSession = Depends(get_db),
    current_user: UsuarioModel = Depends(
        requerir_roles(TipoRol.CLIENTE, TipoRol.ADMIN)
    ),
):
    """
    Actualiza de forma parcial los datos de una mascota (propietario o Admin).
    """
    return await service.actualizar_mascota(db, mascota_id, schema, current_user)


@router.patch("/{mascota_id}/desactivar", response_model=MascotaSalida)
async def desactivar_mascota(
    mascota_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UsuarioModel = Depends(
        requerir_roles(TipoRol.CLIENTE, TipoRol.ADMIN)
    ),
):
    """
    Realiza un borrado lógico desactivando a una mascota.
    """
    return await service.desactivar_mascota(db, mascota_id, current_user)


@router.patch("/{mascota_id}/activar", response_model=MascotaSalida)
async def activar_mascota(
    mascota_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UsuarioModel = Depends(
        requerir_roles(TipoRol.CLIENTE, TipoRol.ADMIN)
    ),
):
    """
    Vuelve a activar una mascota previamente desactivada.
    """
    return await service.activar_mascota(db, mascota_id, current_user)
