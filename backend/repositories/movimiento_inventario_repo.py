from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from backend.enums import TipoMovimiento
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

    async def obtener_totales_stock(self, db: AsyncSession) -> tuple[int, int]:
        stmt = select(
            func.coalesce(
                func.sum(
                    case(
                        (
                            self.model.tipo_movimiento.in_(
                                [TipoMovimiento.ENTRADA, TipoMovimiento.ANULACION]
                            ),
                            self.model.cantidad,
                        ),
                        else_=0,
                    )
                ),
                0,
            ),
            func.coalesce(
                func.sum(
                    case(
                        (
                            self.model.tipo_movimiento == TipoMovimiento.SALIDA,
                            self.model.cantidad,
                        ),
                        else_=0,
                    )
                ),
                0,
            ),
        )
        fila = (await db.execute(stmt)).one()
        return int(fila[0] or 0), int(fila[1] or 0)
