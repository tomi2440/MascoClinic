from sqlalchemy import Column, Integer, String, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from backend.database import Base


class UsuarioModel(Base):
    __tablename__ = "usuarios"

    id_usuario = Column(Integer, primary_key=True, index=True)
    username_usuario = Column(String(50), unique=True, nullable=False)
    nombre_usuario = Column(String(50), nullable=False)
    apellido_usuario = Column(String(50), nullable=False)
    telefono_usuario = Column(String(50), unique=True, nullable=False)
    email_usuario = Column(String(100), unique=True, nullable=False)
    password_usuario = Column(String(100), nullable=False)
    estado_usuario = Column(Boolean, default=True)
    role_id = Column(Integer, ForeignKey("roles.rol_id"), nullable=False)

    role = relationship("RoleModel", back_populates="usuarios")
    mascotas = relationship("MascotaModel", back_populates="usuario")
    citas = relationship("CitaModel", back_populates="usuario")
    ventas = relationship("VentaModel", back_populates="usuario")
