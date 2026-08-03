from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from backend.database import get_db
from backend.services.cita_service import CitaService
from backend.schemas.cita_schema import (
    CitaCrear,
    CitaActualizar,
    CitaSalida,
)

router = APIRouter(prefix="/citas", tags=["Citas"])
service = CitaService()


@router.post("/", response_model=CitaSalida, status_code=status.HTTP_201_CREATED)
async def agregar_cita(schema: CitaCrear, db: AsyncSession = Depends(get_db)):
    """
    Registra una nueva cita en el sistema.
    """
    nueva_cita = await service.crear_cita(db, schema)
    return nueva_cita


# Corregido: Recibe la fecha por parámetro en la URL y retorna una lista
@router.get("/dia/{fecha}", response_model=list[CitaSalida])
async def listar_citas_dia(fecha: str, db: AsyncSession = Depends(get_db)):
    """
    Lista todas las citas de un día específico (formato YYYY-MM-DD).
    """
    citas = await service.listar_citas_dia(db, fecha)
    return citas


# Corregido: Ruta limpia y response_model como lista
@router.get("/pendientes", response_model=list[CitaSalida])
async def listar_citas_pendientes(db: AsyncSession = Depends(get_db)):
    """
    Lista todas las citas pendientes registradas en el sistema.
    """
    citas = await service.listar_citas_pendientes(db)
    return citas


# Corregido: Prefijo claro para evitar choques y response_model como lista
@router.get("/usuario/{usuario_id}", response_model=list[CitaSalida])
async def listar_citas_usuario(usuario_id: int, db: AsyncSession = Depends(get_db)):
    """
    Lista todas las citas asociadas a un usuario específico.
    """
    citas = await service.listar_citas_por_usuario(db, usuario_id)
    return citas


# Corregido: Prefijo claro para evitar choques y response_model como lista
@router.get("/veterinario/{veterinario_id}", response_model=list[CitaSalida])
async def listar_citas_veterinario(
    veterinario_id: int, db: AsyncSession = Depends(get_db)
):
    """
    Lista todas las citas asociadas a un veterinario específico.
    """
    citas = await service.listar_citas_por_veterinario(db, veterinario_id)
    return citas


@router.patch("/{cita_id}", response_model=CitaSalida)
async def actualizar_cita(
    cita_id: int, schema: CitaActualizar, db: AsyncSession = Depends(get_db)
):
    """
    Actualiza de forma parcial los datos de una cita.
    """
    return await service.actualizar_cita(db, cita_id, schema)


@router.patch("/{cita_id}/confirmar", response_model=CitaSalida)
async def confirmar_cita(cita_id: int, db: AsyncSession = Depends(get_db)):
    """
    Confirma una cita pendiente.
    """
    return await service.confirmar_cita(db, cita_id)


@router.patch("/{cita_id}/cancelar", response_model=CitaSalida)
async def cancelar_cita(cita_id: int, db: AsyncSession = Depends(get_db)):
    """
    Cancela una cita pendiente.
    """
    return await service.cancelar_cita(db, cita_id)