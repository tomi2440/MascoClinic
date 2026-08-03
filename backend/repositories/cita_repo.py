from backend.repositories.repo_base import BaseRepo
from backend.models.cita_model import CitaModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, cast, Date
from backend.enums import EstadoCita
from datetime import datetime


class CitaRepo(BaseRepo[CitaModel]):
    def __init__(self):
        super().__init__(CitaModel)

    async def obtener_citas_dia(
        self, db: AsyncSession, fecha: datetime
    ) -> list[CitaModel]:
        peticion = await db.execute(
            select(self.model).where(cast(self.model.fecha_hora_cita, Date) == fecha.date())
        )
        return list(peticion.scalars().all())

    async def obtener_citas_pendientes(self, db: AsyncSession) -> list[CitaModel]:
        peticion = await db.execute(
            select(self.model).where(self.model.estado_cita == EstadoCita.PENDIENTE).order_by(self.model.fecha_hora_cita.asc())
        )
        return list(peticion.scalars().all())

    async def obtener_citas_por_usuario(
        self, db: AsyncSession, usuario_id: int
    ) -> list[CitaModel]:
        peticion = await db.execute(
            select(self.model).where(self.model.id_usuario == usuario_id).order_by(self.model.fecha_hora_cita.asc())
        )
        return list(peticion.scalars().all())
    async def obtener_citas_por_veterinario(
        self, db: AsyncSession, veterinario_id: int
    ) -> list[CitaModel]:
        peticion = await db.execute(
            select(self.model).where(self.model.id_veterinario == veterinario_id).order_by(self.model.fecha_hora_cita.asc())
        )
        return list(peticion.scalars().all())

    async def cancelar_cita(self, db: AsyncSession, id: int) -> CitaModel | None:
        return await self.actualizar(db, id, {"estado_cita": EstadoCita.CANCELADA})

    async def confirmar_cita(self, db: AsyncSession, id: int) -> CitaModel | None:
        return await self.actualizar(db, id, {"estado_cita": EstadoCita.CONFIRMADA})

    async def obtener_por_mascota_y_fecha(
        self, db: AsyncSession, mascota_id: int, fecha_cita: datetime
    ) -> CitaModel | None:
        peticion = await db.execute(
            select(self.model).where(self.model.id_mascota == mascota_id, self.model.fecha_hora_cita == fecha_cita)
        )
        return peticion.scalars().first()
    async def obtener_por_veterinario_y_fecha(
        self, db: AsyncSession, veterinario_id: int, fecha_cita: datetime
    ) -> CitaModel | None:
        peticion = await db.execute(
            select(self.model).where(self.model.id_veterinario == veterinario_id, self.model.fecha_hora_cita == fecha_cita)
        )
        return peticion.scalars().first()