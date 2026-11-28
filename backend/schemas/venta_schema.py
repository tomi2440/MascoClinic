from datetime import datetime
from decimal import Decimal
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field
from backend.enums import TipoMovimiento
from backend.schemas.detalle_venta_schema import DetalleVentaSalida


class DetalleCompra(BaseModel):
    producto_id: int = Field(..., description="ID del producto a comprar")
    cantidad: int = Field(..., gt=0, description="Cantidad del producto a comprar")


class VentaCrear(BaseModel):
    usuario_id: Optional[int] = Field(
        None, description="ID del cliente (se toma del token si no es Finanzas/Admin)"
    )
    detalles: list[DetalleCompra] = Field(
        ..., min_length=1, description="Lista de productos a comprar"
    )


class VentaInicial(BaseModel):
    usuario_id: int = Field(..., description="ID del usuario que realiza la venta")
    fecha_venta: datetime = Field(..., description="Fecha y hora de la venta")
    total_venta: Decimal = Field(..., gt=0, description="Total de la venta")


class VentaSalida(VentaInicial):
    venta_id: int = Field(..., description="ID de la venta")
    estado_venta: bool = Field(
        ..., description="Estado de la venta (activa/inactiva)"
    )
    detalle_ventas: list[DetalleVentaSalida] = Field(
        default_factory=list, description="Detalles de productos vendidos"
    )

    model_config = ConfigDict(from_attributes=True)


class VentaActualizar(BaseModel):
    estado_venta: Optional[bool] = Field(
        None, description="Estado de la venta (activa/inactiva)"
    )


class MovimientoInventarioSalida(BaseModel):
    movimiento_id: int
    producto_id: int
    usuario_id: int
    tipo_movimiento: TipoMovimiento
    cantidad: int
    motivo: Optional[str] = None
    fecha_movimiento: datetime

    model_config = ConfigDict(from_attributes=True)


class ResumenFinancieroSalida(BaseModel):
    total_ventas_activas: int
    total_ventas_anuladas: int
    ingresos_totales: Decimal
    total_entradas_stock: int
    total_salidas_stock: int
    productos_stock_bajo: int
    productos_agotados: int
