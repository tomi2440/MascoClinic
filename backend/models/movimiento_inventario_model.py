from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, Enum, ForeignKey, Integer, String
from sqlalchemy.orm import relationship
from backend.database import Base
from backend.enums import TipoMovimiento


class MovimientoInventarioModel(Base):
    __tablename__ = "movimientos_inventario"

    movimiento_id = Column(Integer, primary_key=True, index=True)
    producto_id = Column(
        Integer, ForeignKey("producto_tienda.producto_id"), nullable=False
    )
    usuario_id = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=False)
    tipo_movimiento = Column(Enum(TipoMovimiento), nullable=False)
    cantidad = Column(Integer, nullable=False)
    motivo = Column(String(255), nullable=True)
    fecha_movimiento = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    producto_tienda = relationship(
        "ProductoTiendaModel", back_populates="movimientos"
    )
    usuario = relationship("UsuarioModel")
