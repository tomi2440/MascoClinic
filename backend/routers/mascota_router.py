from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from backend.database import get_db
from backend.services.mascota_service import MascotaService
from backend.schemas.mascota_schema import (
    MascotaInicial,
    MascotaActualizar,
    MascotaSalida,
)

router = APIRouter(prefix="/mascotas", tags=["Mascotas"])
service = MascotaService()


@router.post("/", response_model=MascotaSalida, status_code=status.HTTP_201_CREATED)
async def agregar_mascota(schema: MascotaInicial, db: AsyncSession = Depends(get_db)):
    """
    Registra una nueva mascota en el sistema.
    """
    nueva_mascota = await service.crear_mascota(db, schema)
    return nueva_mascota


@router.get("/", response_model=list[MascotaSalida])
async def listar_mascotas(usuario_id: int, db: AsyncSession = Depends(get_db)):
    """
    Lista todas las mascotas registradas en el sistema.
    """
    mascotas = await service.listar_mascotas_por_usuario(db, usuario_id)
    return mascotas


@router.patch("/{mascota_id}", response_model=MascotaSalida)
async def actualizar_mascota(
    mascota_id: int, schema: MascotaActualizar, db: AsyncSession = Depends(get_db)
):
    """
    Actualiza de forma parcial los datos de una mascota.
    """
    return await service.actualizar_mascota(db, mascota_id, schema)


@router.patch("/{mascota_id}/desactivar", response_model=MascotaSalida)
async def desactivar_mascota(mascota_id: int, db: AsyncSession = Depends(get_db)):
    """
    Realiza un borrado lógico desactivando a una mascota.
    """
    return await service.desactivar_mascota(db, mascota_id)


@router.patch("/{mascota_id}/activar", response_model=MascotaSalida)
async def activar_mascota(mascota_id: int, db: AsyncSession = Depends(get_db)):
    """
    Vuelve a activar una mascota previamente desactivada.
    """
    return await service.activar_mascota(db, mascota_id)
