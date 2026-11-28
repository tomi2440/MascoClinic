from sqlalchemy import Boolean, Column, Enum, Integer, String
from sqlalchemy.orm import relationship

from backend.database import Base
from backend.enums import TipoRol
from backend.models.cita_model import CitaModel


class UsuarioModel(Base):
    __tablename__ = "usuarios"

    id_usuario = Column(Integer, primary_key=True, index=True)
    username_usuario = Column(String(50), unique=True, nullable=False)
    nombre_usuario = Column(String(50), nullable=False)
    apellido_usuario = Column(String(50), nullable=False)
    telefono_usuario = Column(String(50), unique=True, nullable=False)
    email_usuario = Column(String(100), unique=True, nullable=False)
    password_usuario = Column(String(255), nullable=False)
    estado_usuario = Column(Boolean, default=True)
    role_id = Column(Enum(TipoRol), nullable=False)

    mascotas = relationship("MascotaModel", back_populates="usuario")
    citas = relationship(
        "CitaModel", back_populates="usuario", foreign_keys=[CitaModel.id_usuario]
    )
    ventas = relationship("VentaModel", back_populates="usuario")
    notificaciones = relationship("NotificacionModel", back_populates="usuario")
