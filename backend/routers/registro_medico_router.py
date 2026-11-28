from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.seguridad import get_current_user, requerir_roles
from backend.database import get_db
from backend.enums import TipoRol
from backend.models.usuario_model import UsuarioModel
from backend.schemas.registro_medico_schema import (
    RegistroMedicoActualizar,
    RegistroMedicoInicial,
    RegistroMedicoSalida,
)
from backend.services.registro_medico_service import RegistroMedicoService

router = APIRouter(prefix="/registros", tags=["Registros Médicos"])
service = RegistroMedicoService()


@router.post(
    "/",
    response_model=RegistroMedicoSalida,
    status_code=status.HTTP_201_CREATED,
)
async def crear_registro(
    schema: RegistroMedicoInicial,
    db: AsyncSession = Depends(get_db),
    current_user: UsuarioModel = Depends(
        requerir_roles(TipoRol.VETERINARIO, TipoRol.ADMIN)
    ),
):
    """
    Crea el registro médico y biométrico de una cita confirmada y marca la cita como completada.
    """
    return await service.crear_registro(db, schema, current_user)


@router.get("/cita/{id_cita}", response_model=RegistroMedicoSalida)
async def obtener_registro_por_cita(
    id_cita: int,
    db: AsyncSession = Depends(get_db),
    current_user: UsuarioModel = Depends(get_current_user),
):
    """
    Obtiene el registro médico de una cita específica.
    """
    return await service.obtener_registro_por_cita(db, id_cita, current_user)


@router.get("/mascota/{id_mascota}", response_model=list[RegistroMedicoSalida])
async def obtener_historial_por_mascota(
    id_mascota: int,
    db: AsyncSession = Depends(get_db),
    current_user: UsuarioModel = Depends(get_current_user),
):
    """
    Obtiene el historial médico y biométrico completo de una mascota.
    """
    return await service.obtener_historial_por_mascota(db, id_mascota, current_user)


@router.patch("/{id_registro}", response_model=RegistroMedicoSalida)
async def actualizar_registro(
    id_registro: int,
    schema: RegistroMedicoActualizar,
    db: AsyncSession = Depends(get_db),
    current_user: UsuarioModel = Depends(
        requerir_roles(TipoRol.VETERINARIO, TipoRol.ADMIN)
    ),
):
    """
    Actualiza de forma parcial un registro médico (solo Veterinario asignado o Admin).
    """
    return await service.actualizar_registro(db, id_registro, schema, current_user)
