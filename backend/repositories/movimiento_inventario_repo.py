from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from backend.models.movimiento_inventario_model import MovimientoInventarioModel
from backend.repositories.repo_base import BaseRepo


class MovimientoInventarioRepo(BaseRepo[MovimientoInventarioModel]):
    def __init__(self):
        super().__init__(MovimientoInventarioModel)

    async def obtener_todos_ordenados(
        self, db: AsyncSession
    ) -> list[MovimientoInventarioModel]:
        peticion = await db.execute(
            select(self.model).order_by(self.model.fecha_movimiento.desc())
        )
        return list(peticion.scalars().all())

    async def obtener_por_producto(
        self, db: AsyncSession, producto_id: int
    ) -> list[MovimientoInventarioModel]:
        peticion = await db.execute(
            select(self.model)
            .where(self.model.producto_id == producto_id)
            .order_by(self.model.fecha_movimiento.desc())
        )
        return list(peticion.scalars().all())
