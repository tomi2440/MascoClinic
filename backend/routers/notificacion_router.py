from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.seguridad import get_current_user
from backend.database import get_db
from backend.models.usuario_model import UsuarioModel
from backend.schemas.notificacion_schema import NotificacionSalida
from backend.services.notificacion_service import NotificacionService

router = APIRouter(prefix="/notificaciones", tags=["Notificaciones"])
service = NotificacionService()


@router.get("/", response_model=list[NotificacionSalida])
async def listar_notificaciones(
    db: AsyncSession = Depends(get_db),
    current_user: UsuarioModel = Depends(get_current_user),
):
    """
    Lista las notificaciones del usuario autenticado e incluye recordatorios de citas cercanas.
    """
    return await service.listar_notificaciones_usuario(db, current_user)


@router.patch("/leer-todas")
async def marcar_todas_leidas(
    db: AsyncSession = Depends(get_db),
    current_user: UsuarioModel = Depends(get_current_user),
):
    """
    Marca todas las notificaciones del usuario autenticado como leídas.
    """
    return await service.marcar_todas_leidas(db, current_user)


@router.patch("/{id_notificacion}/leer", response_model=NotificacionSalida)
async def marcar_notificacion_leida(
    id_notificacion: int,
    db: AsyncSession = Depends(get_db),
    current_user: UsuarioModel = Depends(get_current_user),
):
    """
    Marca una notificación específica como leída.
    """
    return await service.marcar_leida(db, id_notificacion, current_user)
