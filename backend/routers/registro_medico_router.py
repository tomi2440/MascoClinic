from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from backend.database import get_db
from backend.services.registro_medico_service import RegistroMedicoService
from backend.schemas.registro_medico_schema import (
    RegistroMedicoInicial,
    RegistroMedicoActualizar,
    RegistroMedicoSalida,
)

router = APIRouter(prefix="/registros", tags=["Registros"])
service = RegistroMedicoService()

@router.post("/", response_model=RegistroMedicoSalida, status_code=status.HTTP_201_CREATED)
async def crear_registro(schema: RegistroMedicoInicial, db: AsyncSession = Depends(get_db)):
    """
    Crea un nuevo registro médico asociado a una cita.
    """
    return await service.crear_registro(db, schema)

@router.get("/cita/{id_cita}", response_model=RegistroMedicoSalida)
async def obtener_registro_por_cita(id_cita: int, db: AsyncSession = Depends(get_db)):
    """
    Obtiene el registro médico de una cita específica.
    """
    return await service.obtener_registro_por_cita(db, id_cita)

@router.patch("/{id_registro}", response_model=RegistroMedicoSalida)
async def actualizar_registro(id_registro: int, schema: RegistroMedicoActualizar, db: AsyncSession = Depends(get_db)):
    """
    Actualiza de forma parcial un registro médico.
    """
    return await service.actualizar_registro(db, id_registro, schema)