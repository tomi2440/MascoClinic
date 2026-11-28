from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from backend.enums import TipoNotificacion
from backend.models.notificacion_model import NotificacionModel
from backend.repositories.repo_base import BaseRepo


class NotificacionRepo(BaseRepo[NotificacionModel]):
    def __init__(self):
        super().__init__(NotificacionModel)

    async def obtener_por_usuario(
        self, db: AsyncSession, usuario_id: int
    ) -> list[NotificacionModel]:
        peticion = await db.execute(
            select(self.model)
            .where(self.model.id_usuario == usuario_id)
            .order_by(self.model.fecha_creacion.desc())
        )
        return list(peticion.scalars().all())

    async def existe_notificacion(
        self,
        db: AsyncSession,
        usuario_id: int,
        tipo: TipoNotificacion,
        mensaje: str,
    ) -> bool:
        peticion = await db.execute(
            select(self.model).where(
                self.model.id_usuario == usuario_id,
                self.model.tipo == tipo,
                self.model.mensaje == mensaje,
            )
        )
        return peticion.scalars().first() is not None

    async def marcar_leida(
        self, db: AsyncSession, id_notificacion: int
    ) -> NotificacionModel | None:
        return await self.actualizar(db, id_notificacion, {"leida": True})

    async def marcar_todas_leidas(
        self, db: AsyncSession, usuario_id: int
    ) -> None:
        await db.execute(
            update(self.model)
            .where(self.model.id_usuario == usuario_id, self.model.leida == False)
            .values(leida=True)
        )
        await db.commit()
