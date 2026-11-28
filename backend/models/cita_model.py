from sqlalchemy import Column, Integer, String, Enum, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from backend.database import Base
from backend.enums import EstadoCita


class CitaModel(Base):
    __tablename__ = "citas"

    id_cita = Column(Integer, primary_key=True, index=True)
    fecha_hora_cita = Column(DateTime(timezone=True), nullable=False)
    motivo_cita = Column(String(100), nullable=False)
    estado_cita = Column(
        Enum(EstadoCita), default=EstadoCita.PENDIENTE, nullable=False
    )
    motivo_cancelacion = Column(String(255), nullable=True)
    fecha_propuesta = Column(DateTime(timezone=True), nullable=True)
    propuesta_por_id = Column(
        Integer, ForeignKey("usuarios.id_usuario"), nullable=True
    )
    id_mascota = Column(Integer, ForeignKey("mascotas.id_mascota"), nullable=False)
    id_usuario = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=False)
    id_veterinario = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=True)

    mascota = relationship("MascotaModel", back_populates="citas")
    usuario = relationship(
        "UsuarioModel", back_populates="citas", foreign_keys=[id_usuario]
    )
    veterinario = relationship("UsuarioModel", foreign_keys=[id_veterinario])
    propuesta_por = relationship("UsuarioModel", foreign_keys=[propuesta_por_id])
    registros_medicos = relationship("RegistroMedicoModel", back_populates="citas")
