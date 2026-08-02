from typing import Generic, TypeVar, Type
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

TipoModelo = TypeVar("TipoModelo")


class BaseRepo(Generic[TipoModelo]):
    def __init__(self, model: Type[TipoModelo]):
        self.model = model

    async def obtener_por_id(self, db: AsyncSession, id: int) -> TipoModelo | None:
        return await db.get(self.model, id)

    async def obtener_todos(self, db: AsyncSession) -> list[TipoModelo]:
        peticion = await db.execute(select(self.model))
        return list(peticion.scalars().all())

    async def crear(self, db: AsyncSession, obj_in: TipoModelo) -> TipoModelo:
        db.add(obj_in)
        await db.commit()
        await db.refresh(obj_in)
        return obj_in

    async def actualizar(
        self, db: AsyncSession, id: int, obj_in: dict
    ) -> TipoModelo | None:
        obj = await self.obtener_por_id(db, id)
        if obj:
            for llave, valor in obj_in.items():
                setattr(obj, llave, valor)
            await db.commit()
            await db.refresh(obj)
            return obj
        return None
