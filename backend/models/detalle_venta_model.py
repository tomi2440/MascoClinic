from sqlalchemy import Boolean, Column, ForeignKey, Integer, Numeric
from sqlalchemy.orm import relationship

from backend.database import Base


class DetalleVentaModel(Base):
    __tablename__ = "detalle_ventas"

    detalle_id = Column(Integer, primary_key=True)
    venta_id = Column(Integer, ForeignKey("ventas.venta_id"), nullable=False)
    producto_id = Column(
        Integer, ForeignKey("producto_tienda.producto_id"), nullable=False
    )
    cantidad = Column(Integer, nullable=False)
    precio_unitario = Column(Numeric(10, 2), nullable=False)
    estado_detalle_venta = Column(Boolean, default=True)

    venta = relationship("VentaModel", back_populates="detalle_ventas")
    producto_tienda = relationship(
        "ProductoTiendaModel", back_populates="detalle_ventas"
    )
