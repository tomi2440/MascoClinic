from backend.repositories.repo_base import BaseRepo
from backend.models.producto_tienda_model import ProductoTiendaModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select


class ProductoTiendaRepo(BaseRepo[ProductoTiendaModel]):
    def __init__(self):
        super().__init__(ProductoTiendaModel)

    async def obtener_productos_disponibles(
        self, db: AsyncSession
    ) -> list[ProductoTiendaModel]:
        peticion = await db.execute(
            select(self.model).where(self.model.estado_producto == True)
        )
        return list(peticion.scalars().all())
    async def desactivar_producto(
        self, db: AsyncSession, id: int
    ) -> ProductoTiendaModel | None:
        return await self.actualizar(db, id, {"estado_producto": False})

    async def activar_producto(
        self, db: AsyncSession, id: int
    ) -> ProductoTiendaModel | None:
        return await self.actualizar(db, id, {"estado_producto": True})