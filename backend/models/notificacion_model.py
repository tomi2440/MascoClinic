from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Enum, ForeignKey, Integer, String
from sqlalchemy.orm import relationship
from backend.database import Base
from backend.enums import TipoNotificacion


class NotificacionModel(Base):
    __tablename__ = "notificaciones"

    id_notificacion = Column(Integer, primary_key=True, index=True)
    id_usuario = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=False)
    tipo = Column(Enum(TipoNotificacion), nullable=False)
    mensaje = Column(String(255), nullable=False)
    leida = Column(Boolean, default=False, nullable=False)
    fecha_creacion = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    usuario = relationship("UsuarioModel", back_populates="notificaciones")
