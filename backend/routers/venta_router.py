from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from backend.database import get_db
from backend.services.venta_service import VentaService
from backend.schemas.venta_schema import (
    VentaCrear, VentaSalida
)

router = APIRouter(prefix="/ventas", tags=["Ventas"])
service = VentaService()

@router.post("/", response_model=VentaSalida, status_code=status.HTTP_201_CREATED)
async def agregar_venta(schema: VentaCrear, db: AsyncSession = Depends(get_db)):
    """
    Registra/procesa una nueva venta (compra) en el sistema.
    """
    nueva_venta = await service.procesar_compra(db, schema)
    return nueva_venta

# Corregido: Retorna un solo objeto (VentaSalida) en lugar de una lista
@router.get("/{venta_id}", response_model=VentaSalida)
async def buscar_venta_por_id(venta_id: int, db: AsyncSession = Depends(get_db)):
    """
    Busca una venta específica por su ID.
    """
    venta = await service.obtener_venta_por_id(db, venta_id)
    return venta

# Corregido: Prefijo claro para evitar colisión con {venta_id}
@router.get("/usuario/{usuario_id}", response_model=list[VentaSalida])
async def buscar_ventas_de_usuario(usuario_id: int, db: AsyncSession = Depends(get_db)):
    """
    Lista el historial de ventas de un usuario específico.
    """
    ventas = await service.obtener_historial_usuario(db, usuario_id)
    return ventas

# Corregido: Ruta más descriptiva y sin schema innecesario
@router.patch("/{venta_id}/anular", response_model=VentaSalida)
async def anular_venta(venta_id: int, db: AsyncSession = Depends(get_db)):
    """
    Anula una venta (borrado lógico).
    """
    venta = await service.anular_venta(db, venta_id)
    return venta