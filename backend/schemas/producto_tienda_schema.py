from decimal import Decimal
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class ProductoTiendaInicial(BaseModel):
    nombre_producto: str = Field(
        ..., min_length=1, max_length=100, description="Nombre del producto"
    )
    descripcion_producto: str = Field(
        ..., min_length=1, max_length=500, description="Descripción del producto"
    )
    precio_producto: Decimal = Field(..., gt=0, description="Precio del producto")
    stock_producto: int = Field(..., ge=0, description="Cantidad disponible en stock")
    stock_minimo: int = Field(
        5, ge=0, description="Umbral mínimo para generar alertas de stock bajo"
    )


class ProductoTiendaSalida(BaseModel):
    producto_id: int = Field(..., description="ID del producto")
    nombre_producto: str = Field(..., description="Nombre del producto")
    descripcion_producto: Optional[str] = Field(
        None, description="Descripción del producto"
    )
    precio_producto: Decimal = Field(..., description="Precio del producto")
    stock_producto: int = Field(..., description="Cantidad disponible en stock")
    stock_minimo: int = Field(
        ..., description="Umbral mínimo para generar alertas de stock bajo"
    )
    estado_producto: bool = Field(
        ..., description="Estado del producto (activo/inactivo)"
    )

    model_config = ConfigDict(from_attributes=True)


class ProductoTiendaActualizar(BaseModel):
    nombre_producto: Optional[str] = Field(
        None, min_length=1, max_length=100, description="Nombre del producto"
    )
    estado_producto: Optional[bool] = Field(
        None, description="Estado del producto (activo/inactivo)"
    )
    descripcion_producto: Optional[str] = Field(
        None, min_length=1, max_length=500, description="Descripción del producto"
    )
    precio_producto: Optional[Decimal] = Field(
        None, gt=0, description="Precio del producto"
    )
    stock_producto: Optional[int] = Field(
        None, ge=0, description="Cantidad disponible en stock"
    )
    stock_minimo: Optional[int] = Field(
        None, ge=0, description="Umbral mínimo para alertas de stock bajo"
    )


class ReponerStockSchema(BaseModel):
    cantidad: int = Field(..., gt=0, description="Cantidad de unidades a ingresar")
    motivo: str = Field(
        default="Reposición de inventario",
        min_length=1,
        max_length=255,
        description="Motivo de la entrada de inventario",
    )


class AlertaStockSalida(BaseModel):
    producto_id: int
    nombre_producto: str
    stock_producto: int
    stock_minimo: int
    nivel_alerta: str
