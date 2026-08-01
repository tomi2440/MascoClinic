from sqlalchemy import Boolean, Column, ForeignKey, Integer, Numeric, DateTime
from datetime import datetime
from sqlalchemy.orm import relationship
from backend.database import Base


class VentaModel(Base):
    __tablename__ = "ventas"

    venta_id = Column(Integer, primary_key=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=False)
    fecha_venta = Column(DateTime, default=datetime.now, nullable=False)
    total_venta = Column(Numeric(10, 2), nullable=False)
    estado_venta = Column(Boolean, default=True)

    detalle_ventas = relationship("DetalleVentaModel", back_populates="venta")
    usuario = relationship("UsuarioModel", back_populates="ventas")
