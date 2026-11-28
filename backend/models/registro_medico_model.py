from datetime import UTC, datetime

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from backend.database import Base


class RegistroMedicoModel(Base):
    __tablename__ = "registros_medicos"

    id_registro_medico = Column(Integer, primary_key=True, index=True)
    id_cita = Column(Integer, ForeignKey("citas.id_cita"), unique=True, nullable=False)
    peso_mascota = Column(Float, nullable=False)
    temperatura_mascota = Column(Float, nullable=True)
    frecuencia_cardiaca = Column(Integer, nullable=True)
    sintomas_mascota = Column(String(255), nullable=False)
    diagnostico_mascota = Column(String(255), nullable=False)
    tratamiento_mascota = Column(String(255), nullable=False)
    fecha_registro = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
    )
    estado_registro_medico = Column(Boolean, default=True)

    citas = relationship("CitaModel", back_populates="registros_medicos")
