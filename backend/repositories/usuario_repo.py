from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from backend.enums import TipoRol
from backend.models.usuario_model import UsuarioModel
from backend.repositories.repo_base import BaseRepo


class UsuarioRepo(BaseRepo[UsuarioModel]):
    def __init__(self):
        super().__init__(UsuarioModel)

    async def obtener_por_email(
        self, db: AsyncSession, email: str
    ) -> UsuarioModel | None:
        peticion = await db.execute(
            select(self.model).where(self.model.email_usuario == email)
        )
        return peticion.scalars().first()

    async def obtener_por_username(
        self, db: AsyncSession, username: str
    ) -> UsuarioModel | None:
        peticion = await db.execute(
            select(self.model).where(self.model.username_usuario == username)
        )
        return peticion.scalars().first()

    async def obtener_por_telefono(
        self, db: AsyncSession, telefono: str
    ) -> UsuarioModel | None:
        peticion = await db.execute(
            select(self.model).where(self.model.telefono_usuario == telefono)
        )
        return peticion.scalars().first()

    async def obtener_por_rol(
        self, db: AsyncSession, rol: TipoRol
    ) -> list[UsuarioModel]:
        peticion = await db.execute(
            select(self.model).where(
                self.model.role_id == rol, self.model.estado_usuario == True
            )
        )
        return list(peticion.scalars().all())

    async def desactivar_usuario(
        self, db: AsyncSession, id: int
    ) -> UsuarioModel | None:
        return await self.actualizar(db, id, {"estado_usuario": False})

    async def activar_usuario(
        self, db: AsyncSession, id: int
    ) -> UsuarioModel | None:
        return await self.actualizar(db, id, {"estado_usuario": True})
