from pydantic import BaseModel, ConfigDict, Field
from decimal import Decimal
from typing import Optional

class ProductoTiendaInicial(BaseModel):
    nombre_producto: str = Field(..., min_length=1, max_length=100, description="Nombre del producto")
    descripcion_producto: str = Field(..., min_length=1, max_length=500, description="Descripción del producto")
    precio_producto: Decimal = Field(..., gt=0, description="Precio del producto")
    stock_producto: int = Field(..., ge=0, description="Cantidad disponible en stock")

class ProductoTiendaSalida(ProductoTiendaInicial):
    id_producto: int = Field(..., description="ID del producto")
    estado_producto: bool = Field(..., description="Estado del producto (activo/inactivo)")

    model_config = ConfigDict(from_attributes=True)

class ProductoTiendaActualizar(BaseModel):
    estado_producto: Optional[bool] = Field(None, description="Estado del producto (activo/inactivo)")
    descripcion_producto: Optional[str] = Field(None, min_length=1, max_length=500, description="Descripción del producto")
    precio_producto: Optional[Decimal] = Field(None, gt=0, description="Precio del producto")
    stock_producto: Optional[int] = Field(None, ge=0, description="Cantidad disponible en stock")