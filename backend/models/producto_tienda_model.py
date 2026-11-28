from sqlalchemy import Boolean, Column, Integer, String, Text, Numeric
from sqlalchemy.orm import relationship
from backend.database import Base


class ProductoTiendaModel(Base):
    __tablename__ = "producto_tienda"

    producto_id = Column(Integer, primary_key=True)
    nombre_producto = Column(String(100), nullable=False)
    descripcion_producto = Column(Text)
    precio_producto = Column(Numeric(10, 2), nullable=False)
    stock_producto = Column(Integer, nullable=False)
    stock_minimo = Column(Integer, default=5, nullable=False)
    estado_producto = Column(Boolean, default=True)

    detalle_ventas = relationship(
        "DetalleVentaModel", back_populates="producto_tienda"
    )
    movimientos = relationship(
        "MovimientoInventarioModel", back_populates="producto_tienda"
    )
