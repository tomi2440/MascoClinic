from sqlalchemy import Boolean, Column, ForeignKey, Integer, Numeric, DateTime
from backend.models.detalle_venta_model import DetalleVentaModel
from datetime import datetime
from sqlalchemy.orm import relationship, Mapped
from backend.database import Base
from typing import List


class VentaModel(Base):
    __tablename__ = "ventas"

    venta_id = Column(Integer, primary_key=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=False)
    fecha_venta = Column(DateTime, default=datetime.now, nullable=False)
    total_venta = Column(Numeric(10, 2), nullable=False)
    estado_venta = Column(Boolean, default=True)

    usuario = relationship("UsuarioModel", back_populates="ventas")
    detalle_ventas: Mapped[List["DetalleVentaModel"]] = relationship("DetalleVentaModel", back_populates="venta")