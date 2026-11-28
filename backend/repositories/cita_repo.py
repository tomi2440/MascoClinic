from datetime import date, datetime, timedelta, timezone
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from backend.enums import EstadoCita
from backend.models.cita_model import CitaModel
from backend.repositories.repo_base import BaseRepo


def normalizar_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


class CitaRepo(BaseRepo[CitaModel]):
    def __init__(self):
        super().__init__(CitaModel)

    async def obtener_citas_dia(
        self, db: AsyncSession, fecha: date
    ) -> list[CitaModel]:
        inicio = datetime(fecha.year, fecha.month, fecha.day, tzinfo=timezone.utc)
        fin = inicio + timedelta(days=1)
        peticion = await db.execute(
            select(self.model)
            .where(
                self.model.fecha_hora_cita >= inicio,
                self.model.fecha_hora_cita < fin,
            )
            .order_by(self.model.fecha_hora_cita.asc())
        )
        return list(peticion.scalars().all())

    async def obtener_citas_dia_veterinario(
        self, db: AsyncSession, veterinario_id: int, fecha: date
    ) -> list[CitaModel]:
        inicio = datetime(fecha.year, fecha.month, fecha.day, tzinfo=timezone.utc)
        fin = inicio + timedelta(days=1)
        peticion = await db.execute(
            select(self.model)
            .where(
                self.model.id_veterinario == veterinario_id,
                self.model.estado_cita != EstadoCita.CANCELADA,
                self.model.fecha_hora_cita >= inicio,
                self.model.fecha_hora_cita < fin,
            )
            .order_by(self.model.fecha_hora_cita.asc())
        )
        return list(peticion.scalars().all())

    async def obtener_citas_pendientes(self, db: AsyncSession) -> list[CitaModel]:
        peticion = await db.execute(
            select(self.model)
            .where(self.model.estado_cita == EstadoCita.PENDIENTE)
            .order_by(self.model.fecha_hora_cita.asc())
        )
        return list(peticion.scalars().all())

    async def obtener_citas_por_usuario(
        self, db: AsyncSession, usuario_id: int
    ) -> list[CitaModel]:
        peticion = await db.execute(
            select(self.model)
            .where(self.model.id_usuario == usuario_id)
            .order_by(self.model.fecha_hora_cita.asc())
        )
        return list(peticion.scalars().all())

    async def obtener_citas_por_veterinario(
        self, db: AsyncSession, veterinario_id: int
    ) -> list[CitaModel]:
        peticion = await db.execute(
            select(self.model)
            .where(self.model.id_veterinario == veterinario_id)
            .order_by(self.model.fecha_hora_cita.asc())
        )
        return list(peticion.scalars().all())

    async def existe_solapamiento(
        self,
        db: AsyncSession,
        fecha_hora: datetime,
        duracion_minutos: int,
        veterinario_id: int | None = None,
        usuario_id: int | None = None,
        mascota_id: int | None = None,
        excluir_cita_id: int | None = None,
    ) -> CitaModel | None:
        fecha_utc = normalizar_utc(fecha_hora)
        ventana = timedelta(minutes=duracion_minutos)
        inicio = fecha_utc - ventana
        fin = fecha_utc + ventana

        filtros = [
            self.model.estado_cita != EstadoCita.CANCELADA,
            self.model.fecha_hora_cita > inicio,
            self.model.fecha_hora_cita < fin,
        ]
        if veterinario_id is not None:
            filtros.append(self.model.id_veterinario == veterinario_id)
        if usuario_id is not None:
            filtros.append(self.model.id_usuario == usuario_id)
        if mascota_id is not None:
            filtros.append(self.model.id_mascota == mascota_id)
        if excluir_cita_id is not None:
            filtros.append(self.model.id_cita != excluir_cita_id)

        peticion = await db.execute(select(self.model).where(*filtros))
        return peticion.scalars().first()

    async def obtener_citas_proximas(
        self,
        db: AsyncSession,
        usuario_id: int,
        es_veterinario: bool,
        desde: datetime,
        hasta: datetime,
    ) -> list[CitaModel]:
        filtro_persona = (
            self.model.id_veterinario == usuario_id
            if es_veterinario
            else self.model.id_usuario == usuario_id
        )
        peticion = await db.execute(
            select(self.model)
            .where(
                filtro_persona,
                self.model.estado_cita.in_(
                    [EstadoCita.PENDIENTE, EstadoCita.CONFIRMADA]
                ),
                self.model.fecha_hora_cita >= desde,
                self.model.fecha_hora_cita <= hasta,
            )
            .order_by(self.model.fecha_hora_cita.asc())
        )
        return list(peticion.scalars().all())

    async def confirmar_cita(self, db: AsyncSession, id: int) -> CitaModel | None:
        return await self.actualizar(db, id, {"estado_cita": EstadoCita.CONFIRMADA})

    async def marcar_completada(self, db: AsyncSession, id: int) -> CitaModel | None:
        return await self.actualizar(db, id, {"estado_cita": EstadoCita.COMPLETADA})
