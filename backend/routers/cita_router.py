from datetime import date
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.seguridad import get_current_user, requerir_roles
from backend.database import get_db
from backend.enums import TipoRol
from backend.models.usuario_model import UsuarioModel
from backend.schemas.cita_schema import (
    CitaActualizar,
    CitaCancelar,
    CitaCrear,
    CitaProponerFecha,
    CitaSalida,
    HorarioDisponibleSalida,
)
from backend.services.cita_service import CitaService

router = APIRouter(prefix="/citas", tags=["Citas"])
service = CitaService()


@router.post("/", response_model=CitaSalida, status_code=status.HTTP_201_CREATED)
async def agregar_cita(
    schema: CitaCrear,
    db: AsyncSession = Depends(get_db),
    current_user: UsuarioModel = Depends(
        requerir_roles(TipoRol.CLIENTE, TipoRol.ADMIN)
    ),
):
    """
    Registra una nueva cita validando disponibilidad y ausencia de solapamientos.
    """
    return await service.crear_cita(db, schema, current_user)


@router.get("/disponibilidad", response_model=HorarioDisponibleSalida)
async def consultar_disponibilidad(
    veterinario_id: int,
    fecha: date,
    db: AsyncSession = Depends(get_db),
    _: UsuarioModel = Depends(get_current_user),
):
    """
    Devuelve los bloques horarios disponibles y ocupados de un veterinario en una fecha (YYYY-MM-DD).
    """
    return await service.obtener_disponibilidad(db, veterinario_id, fecha)


@router.get("/dia/{fecha}", response_model=list[CitaSalida])
async def listar_citas_dia(
    fecha: date,
    db: AsyncSession = Depends(get_db),
    current_user: UsuarioModel = Depends(
        requerir_roles(TipoRol.VETERINARIO, TipoRol.ADMIN)
    ),
):
    """
    Lista las citas de un día específico (formato YYYY-MM-DD).
    Si el usuario es veterinario, filtra únicamente sus citas asignadas.
    """
    return await service.listar_citas_dia(db, fecha, current_user)


@router.get("/pendientes", response_model=list[CitaSalida])
async def listar_citas_pendientes(
    db: AsyncSession = Depends(get_db),
    current_user: UsuarioModel = Depends(
        requerir_roles(TipoRol.VETERINARIO, TipoRol.ADMIN)
    ),
):
    """
    Lista las citas pendientes por confirmar.
    """
    return await service.listar_citas_pendientes(db, current_user)


@router.get("/usuario/{usuario_id}", response_model=list[CitaSalida])
async def listar_citas_usuario(
    usuario_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UsuarioModel = Depends(get_current_user),
):
    """
    Lista todas las citas asociadas a un cliente específico.
    """
    return await service.listar_citas_por_usuario(db, usuario_id, current_user)


@router.get("/veterinario/{veterinario_id}", response_model=list[CitaSalida])
async def listar_citas_veterinario(
    veterinario_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UsuarioModel = Depends(
        requerir_roles(TipoRol.VETERINARIO, TipoRol.ADMIN)
    ),
):
    """
    Lista todas las citas asociadas a un veterinario específico.
    """
    return await service.listar_citas_por_veterinario(
        db, veterinario_id, current_user
    )


@router.patch("/{cita_id}", response_model=CitaSalida)
async def actualizar_cita(
    cita_id: int,
    schema: CitaActualizar,
    db: AsyncSession = Depends(get_db),
    current_user: UsuarioModel = Depends(
        requerir_roles(TipoRol.CLIENTE, TipoRol.ADMIN)
    ),
):
    """
    Actualiza de forma parcial una cita pendiente revalidando horarios.
    """
    return await service.actualizar_cita(db, cita_id, schema, current_user)


@router.patch("/{cita_id}/confirmar", response_model=CitaSalida)
async def confirmar_cita(
    cita_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UsuarioModel = Depends(
        requerir_roles(TipoRol.VETERINARIO, TipoRol.ADMIN)
    ),
):
    """
    Confirma una cita pendiente (solo veterinario asignado o Admin).
    """
    return await service.confirmar_cita(db, cita_id, current_user)


@router.patch("/{cita_id}/cancelar", response_model=CitaSalida)
async def cancelar_cita(
    cita_id: int,
    schema: CitaCancelar,
    db: AsyncSession = Depends(get_db),
    current_user: UsuarioModel = Depends(
        requerir_roles(TipoRol.CLIENTE, TipoRol.VETERINARIO, TipoRol.ADMIN)
    ),
):
    """
    Cancela una cita indicando el motivo y, opcionalmente, proponiendo una nueva fecha.
    """
    return await service.cancelar_cita(db, cita_id, schema, current_user)


@router.patch("/{cita_id}/proponer-reprogramacion", response_model=CitaSalida)
async def proponer_reprogramacion(
    cita_id: int,
    schema: CitaProponerFecha,
    db: AsyncSession = Depends(get_db),
    current_user: UsuarioModel = Depends(
        requerir_roles(TipoRol.CLIENTE, TipoRol.VETERINARIO, TipoRol.ADMIN)
    ),
):
    """
    Propone una nueva fecha para la cita, quedando pendiente de aceptación de la otra parte.
    """
    return await service.proponer_reprogramacion(db, cita_id, schema, current_user)


@router.patch("/{cita_id}/aceptar-reprogramacion", response_model=CitaSalida)
async def aceptar_reprogramacion(
    cita_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UsuarioModel = Depends(
        requerir_roles(TipoRol.CLIENTE, TipoRol.VETERINARIO, TipoRol.ADMIN)
    ),
):
    """
    Acepta una fecha propuesta por la otra parte y confirma la cita reprogramada.
    """
    return await service.aceptar_reprogramacion(db, cita_id, current_user)
