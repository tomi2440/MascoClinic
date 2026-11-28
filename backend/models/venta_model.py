from datetime import UTC, datetime

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, Numeric
from sqlalchemy.orm import Mapped, relationship

from backend.database import Base
from backend.models.detalle_venta_model import DetalleVentaModel


class VentaModel(Base):
    __tablename__ = "ventas"

    venta_id = Column(Integer, primary_key=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=False)
    fecha_venta = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )
    total_venta = Column(Numeric(10, 2), nullable=False)
    estado_venta = Column(Boolean, default=True)

    usuario = relationship("UsuarioModel", back_populates="ventas")
    detalle_ventas: Mapped[list["DetalleVentaModel"]] = relationship(
        "DetalleVentaModel", back_populates="venta"
    )
