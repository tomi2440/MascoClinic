from sqlalchemy import Column, Integer, Float, String, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from backend.database import Base


class RegistroMedicoModel(Base):
    __tablename__ = "registros_medicos"

    id_registro_medico = Column(Integer, primary_key=True, index=True)
    id_cita = Column(Integer, ForeignKey("citas.id_cita"), nullable=False)
    peso_mascota = Column(Float, nullable=False)
    sintomas_mascota = Column(String(255), nullable=False)
    diagnostico_mascota = Column(String(255), nullable=False)
    tratamiento_mascota = Column(String(255), nullable=False)
    estado_registro_medico = Column(Boolean, default=True)

    citas = relationship("CitaModel", back_populates="registros_medicos")
