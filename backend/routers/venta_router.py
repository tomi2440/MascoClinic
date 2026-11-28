from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.seguridad import get_current_user, requerir_roles
from backend.database import get_db
from backend.enums import TipoRol
from backend.models.usuario_model import UsuarioModel
from backend.schemas.venta_schema import (
    MovimientoInventarioSalida,
    ResumenFinancieroSalida,
    VentaCrear,
    VentaSalida,
)
from backend.services.venta_service import VentaService

router = APIRouter(prefix="/ventas", tags=["Ventas"])
service = VentaService()


@router.post("/", response_model=VentaSalida, status_code=status.HTTP_201_CREATED)
async def agregar_venta(
    schema: VentaCrear,
    db: AsyncSession = Depends(get_db),
    current_user: UsuarioModel = Depends(get_current_user),
):
    """
    Procesa una nueva compra descontando stock y registrando movimientos de inventario.
    """
    return await service.procesar_compra(db, schema, current_user)


@router.get("/finanzas/resumen", response_model=ResumenFinancieroSalida)
async def obtener_resumen_financiero(
    db: AsyncSession = Depends(get_db),
    _: UsuarioModel = Depends(requerir_roles(TipoRol.FINANZAS, TipoRol.ADMIN)),
):
    """
    Devuelve el resumen financiero: ventas, ingresos, entradas, salidas y alertas de stock.
    """
    return await service.obtener_resumen_financiero(db)


@router.get("/finanzas/movimientos", response_model=list[MovimientoInventarioSalida])
async def listar_movimientos_inventario(
    db: AsyncSession = Depends(get_db),
    _: UsuarioModel = Depends(requerir_roles(TipoRol.FINANZAS, TipoRol.ADMIN)),
):
    """
    Lista todo el historial de entradas, salidas y anulaciones de inventario.
    """
    return await service.obtener_movimientos_inventario(db)


@router.get("/usuario/{usuario_id}", response_model=list[VentaSalida])
async def buscar_ventas_de_usuario(
    usuario_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UsuarioModel = Depends(get_current_user),
):
    """
    Lista el historial de ventas de un usuario específico.
    """
    return await service.obtener_historial_usuario(db, usuario_id, current_user)


@router.get("/{venta_id}", response_model=VentaSalida)
async def buscar_venta_por_id(
    venta_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UsuarioModel = Depends(get_current_user),
):
    """
    Busca una venta específica por su ID junto con sus detalles.
    """
    return await service.obtener_venta_por_id(db, venta_id, current_user)


@router.patch("/{venta_id}/anular", response_model=VentaSalida)
async def anular_venta(
    venta_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UsuarioModel = Depends(
        requerir_roles(TipoRol.FINANZAS, TipoRol.ADMIN)
    ),
):
    """
    Anula una venta, restaura el stock de sus productos y registra el movimiento.
    """
    return await service.anular_venta(db, venta_id, current_user)
