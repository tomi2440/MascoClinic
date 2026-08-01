from pydantic import BaseModel, ConfigDict, Field
from datetime import datetime
from decimal import Decimal

class VentaInicial(BaseModel):
    id_usuario: int = Field(..., description="ID del usuario que realiza la venta")
    fecha_venta: datetime = Field(..., description="Fecha y hora de la venta")
    total_venta: Decimal = Field(..., gt=0, description="Total de la venta")

class VentaSalida(VentaInicial):
    id_venta: int = Field(..., description="ID de la venta")
    estado_venta: bool = Field(..., description="Estado de la venta (activa/inactiva)")

    model_config = ConfigDict(from_attributes=True)
