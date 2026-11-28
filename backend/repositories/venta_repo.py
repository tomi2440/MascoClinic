from decimal import Decimal
from sqlalchemy import case, func, select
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

    async def obtener_por_id_con_bloqueo(
        self, db: AsyncSession, id: int
    ) -> VentaModel | None:
        stmt = (
            select(self.model)
            .options(selectinload(self.model.detalle_ventas))
            .where(self.model.venta_id == id)
        )
        if db.bind is not None and db.bind.dialect.name == "postgresql":
            stmt = stmt.with_for_update()
        peticion = await db.execute(stmt)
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

    async def obtener_resumen_ventas(
        self, db: AsyncSession
    ) -> tuple[int, int, Decimal]:
        stmt = select(
            func.count(case((self.model.estado_venta.is_(True), 1))),
            func.count(case((self.model.estado_venta.is_(False), 1))),
            func.coalesce(
                func.sum(
                    case(
                        (self.model.estado_venta.is_(True), self.model.total_venta),
                        else_=Decimal("0.00"),
                    )
                ),
                Decimal("0.00"),
            ),
        )
        fila = (await db.execute(stmt)).one()
        activas = int(fila[0] or 0)
        anuladas = int(fila[1] or 0)
        ingresos = Decimal(str(fila[2] or 0)).quantize(Decimal("0.01"))
        return activas, anuladas, ingresos
