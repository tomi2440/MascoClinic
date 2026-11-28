from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from backend.models.venta_model import VentaModel
from backend.repositories.repo_base import BaseRepo


class VentaRepo(BaseRepo[VentaModel]):
    def __init__(self):
        super().__init__(VentaModel)

    async def obtener_por_id(
        self, db: AsyncSession, id: int
    ) -> VentaModel | None:
        peticion = await db.execute(
            select(self.model)
            .options(selectinload(self.model.detalle_ventas))
            .where(self.model.venta_id == id)
        )
        return peticion.scalars().first()

    async def obtener_todas(self, db: AsyncSession) -> list[VentaModel]:
        peticion = await db.execute(
            select(self.model)
            .options(selectinload(self.model.detalle_ventas))
            .order_by(self.model.fecha_venta.desc())
        )
        return list(peticion.scalars().all())

    async def obtener_ventas_por_usuario(
        self, db: AsyncSession, usuario_id: int
    ) -> list[VentaModel]:
        peticion = await db.execute(
            select(self.model)
            .options(selectinload(self.model.detalle_ventas))
            .where(self.model.usuario_id == usuario_id)
            .order_by(self.model.fecha_venta.desc())
        )
        return list(peticion.scalars().all())

    async def desactivar_venta(
        self, db: AsyncSession, id: int
    ) -> VentaModel | None:
        venta = await self.obtener_por_id(db, id)
        if not venta:
            return None
        venta.estado_venta = False
        await db.commit()
        return await self.obtener_por_id(db, id)
