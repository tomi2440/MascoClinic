from sqlalchemy import Column, Integer, String
from backend.database import Base
from sqlalchemy.orm import relationship


class RoleModel(Base):
    __tablename__ = "roles"

    rol_id = Column(Integer, primary_key=True, index=True)
    nombre_rol = Column(String(50), unique=True, nullable=False)

    usuarios = relationship("UsuarioModel", back_populates="role")
