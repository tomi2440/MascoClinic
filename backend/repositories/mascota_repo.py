from backend.repositories.repo_base import BaseRepo
from backend.models.mascota_model import MascotaModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select


class MascotaRepo(BaseRepo[MascotaModel]):
    def __init__(self):
        super().__init__(MascotaModel)

    async def obtener_por_usuario(
        self, db: AsyncSession, usuario_id: int
    ) -> list[MascotaModel]:
        peticion = await db.execute(
            select(self.model).where(
                self.model.id_usuario == usuario_id, self.model.estado_mascota == True
            )
        )
        return list(peticion.scalars().all())

    async def desactivar_mascota(
        self, db: AsyncSession, id: int
    ) -> MascotaModel | None:
        return await self.actualizar(db, id, {"estado_mascota": False})

    async def activar_mascota(
        self, db: AsyncSession, id: int
    ) -> MascotaModel | None:
        return await self.actualizar(db, id, {"estado_mascota": True})
