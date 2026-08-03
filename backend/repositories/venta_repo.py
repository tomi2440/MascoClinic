from backend.repositories.repo_base import BaseRepo
from backend.models.venta_model import VentaModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

class VentaRepo(BaseRepo[VentaModel]):
    def __init__(self):
        super().__init__(VentaModel)

    async def obtener_ventas_por_usuario(self, db: AsyncSession, usuario_id: int):
        peticion = await db.execute(
            select(self.model).where(self.model.usuario_id == usuario_id)
        )
        return list(peticion.scalars().all())

    async def desactivar_venta(self, db: AsyncSession, id: int) -> VentaModel | None:
        return await self.actualizar(db, id, {"estado_venta": False})
