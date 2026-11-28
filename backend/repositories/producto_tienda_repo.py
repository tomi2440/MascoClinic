from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from backend.models.producto_tienda_model import ProductoTiendaModel
from backend.repositories.repo_base import BaseRepo


class ProductoTiendaRepo(BaseRepo[ProductoTiendaModel]):
    def __init__(self):
        super().__init__(ProductoTiendaModel)

    async def obtener_por_id_con_bloqueo(
        self, db: AsyncSession, producto_id: int
    ) -> ProductoTiendaModel | None:
        stmt = select(self.model).where(self.model.producto_id == producto_id)
        if db.bind is not None and db.bind.dialect.name == "postgresql":
            stmt = stmt.with_for_update()
        peticion = await db.execute(stmt)
        return peticion.scalars().first()

    async def obtener_productos_disponibles(
        self, db: AsyncSession
    ) -> list[ProductoTiendaModel]:
        peticion = await db.execute(
            select(self.model).where(self.model.estado_producto == True)
        )
        return list(peticion.scalars().all())

    async def obtener_productos_alerta_stock(
        self, db: AsyncSession
    ) -> list[ProductoTiendaModel]:
        peticion = await db.execute(
            select(self.model)
            .where(
                self.model.estado_producto == True,
                self.model.stock_producto <= self.model.stock_minimo,
            )
            .order_by(self.model.stock_producto.asc())
        )
        return list(peticion.scalars().all())

    async def obtener_resumen_alertas_stock(
        self, db: AsyncSession
    ) -> tuple[int, int]:
        stmt = select(
            func.count(
                case(
                    (
                        (self.model.stock_producto > 0)
                        & (self.model.stock_producto <= self.model.stock_minimo),
                        1,
                    )
                )
            ),
            func.count(case((self.model.stock_producto == 0, 1))),
        ).where(self.model.estado_producto.is_(True))
        fila = (await db.execute(stmt)).one()
        return int(fila[0] or 0), int(fila[1] or 0)

    async def desactivar_producto(
        self, db: AsyncSession, id: int
    ) -> ProductoTiendaModel | None:
        return await self.actualizar(db, id, {"estado_producto": False})

    async def activar_producto(
        self, db: AsyncSession, id: int
    ) -> ProductoTiendaModel | None:
        return await self.actualizar(db, id, {"estado_producto": True})
