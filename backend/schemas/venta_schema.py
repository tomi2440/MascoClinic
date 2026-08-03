from pydantic import BaseModel, ConfigDict, Field
from datetime import datetime
from decimal import Decimal
from typing import Optional

class DetalleCompra(BaseModel):
    producto_id: int = Field(..., description="ID del producto a comprar")
    cantidad: int = Field(..., gt=0, description="Cantidad del producto a comprar")

class VentaCrear(BaseModel):
    id_usuario: int = Field(..., description="ID del usuario que realiza la venta")
    detalles: list[DetalleCompra] = Field(...,gt=0, description="Lista de detalles de la venta")
    
class VentaInicial(BaseModel):
    id_usuario: int = Field(..., description="ID del usuario que realiza la venta")
    fecha_venta: datetime = Field(..., description="Fecha y hora de la venta")
    total_venta: Decimal = Field(..., gt=0, description="Total de la venta")

class VentaSalida(VentaInicial):
    id_venta: int = Field(..., description="ID de la venta")
    estado_venta: bool = Field(..., description="Estado de la venta (activa/inactiva)")

    model_config = ConfigDict(from_attributes=True)

class VentaActualizar(BaseModel):
    estado_venta: Optional[bool] = Field(None, description="Estado de la venta (activa/inactiva)")