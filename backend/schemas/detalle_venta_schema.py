from pydantic import BaseModel, ConfigDict, Field
from decimal import Decimal

class DetalleVentaInicial(BaseModel):
    id_venta: int = Field(..., description="ID de la venta asociada al detalle de venta")
    id_producto: int = Field(..., description="ID del producto asociado al detalle de venta")
    cantidad: int = Field(..., gt=0, description="Cantidad del producto en el detalle de venta")
    precio_unitario: Decimal = Field(..., gt=0, description="Precio unitario del producto en el detalle de venta")

class DetalleVentaSalida(DetalleVentaInicial):
    id_detalle_venta: int = Field(..., description="ID del detalle de venta")
    estado_detalle_venta: bool = Field(..., description="Estado del detalle de venta (activo/inactivo)")

    model_config = ConfigDict(from_attributes=True)