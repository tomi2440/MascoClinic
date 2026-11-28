from datetime import datetime, timezone
from typing import List
from sqlalchemy import Boolean, Column, ForeignKey, Integer, Numeric, DateTime
from sqlalchemy.orm import relationship, Mapped
from backend.database import Base
from backend.models.detalle_venta_model import DetalleVentaModel


class VentaModel(Base):
    __tablename__ = "ventas"

    venta_id = Column(Integer, primary_key=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=False)
    fecha_venta = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    total_venta = Column(Numeric(10, 2), nullable=False)
    estado_venta = Column(Boolean, default=True)

    usuario = relationship("UsuarioModel", back_populates="ventas")
    detalle_ventas: Mapped[List["DetalleVentaModel"]] = relationship(
        "DetalleVentaModel", back_populates="venta"
    )
