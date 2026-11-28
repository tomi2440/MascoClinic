from sqlalchemy import Boolean, Column, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from backend.database import Base


class MascotaModel(Base):
    __tablename__ = "mascotas"

    id_mascota = Column(Integer, primary_key=True, index=True)
    nombre_mascota = Column(String(50), nullable=False)
    especie_mascota = Column(String(50), nullable=False)
    raza_mascota = Column(String(50), nullable=False)
    edad_mascota = Column(Integer, nullable=False)
    estado_mascota = Column(Boolean, default=True)
    id_usuario = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=False)

    usuario = relationship("UsuarioModel", back_populates="mascotas")
    citas = relationship("CitaModel", back_populates="mascota")
