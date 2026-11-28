from backend.repositories.repo_base import BaseRepo
from backend.models.registro_medico_model import RegistroMedicoModel
from backend.models.cita_model import CitaModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select


class RegistroMedicoRepo(BaseRepo[RegistroMedicoModel]):
    def __init__(self):
        super().__init__(RegistroMedicoModel)

    async def obtener_por_mascota(
        self, db: AsyncSession, mascota_id: int
    ) -> list[RegistroMedicoModel]:
        peticion = await db.execute(
            select(self.model)
            .join(CitaModel, self.model.id_cita == CitaModel.id_cita)
            .where(
                CitaModel.id_mascota == mascota_id,
                self.model.estado_registro_medico.is_(True),
            )
            .order_by(CitaModel.fecha_hora_cita.desc())
        )
        return list(peticion.scalars().all())

    async def obtener_por_cita(
        self, db: AsyncSession, cita_id: int, solo_activos: bool = False
    ) -> RegistroMedicoModel | None:
        filtros = [self.model.id_cita == cita_id]
        if solo_activos:
            filtros.append(self.model.estado_registro_medico.is_(True))
        peticion = await db.execute(select(self.model).where(*filtros))
        return peticion.scalars().first()

    async def desactivar_registro_medico(
        self, db: AsyncSession, id: int
    ) -> RegistroMedicoModel | None:
        return await self.actualizar(db, id, {"estado_registro_medico": False})

    async def activar_registro_medico(
        self, db: AsyncSession, id: int
    ) -> RegistroMedicoModel | None:
        return await self.actualizar(db, id, {"estado_registro_medico": True})
