from backend.repositories.usuario_repo import UsuarioRepo
from backend.models.usuario_model import UsuarioModel
from backend.schemas.usuario_schema import UsuarioCrear, UsuarioActualizar
from sqlalchemy.ext.asyncio import AsyncSession
from backend.core.errores import NotFoundError, ConflictError
from backend.core.seguridad import obtener_password_hash

class UsuarioService:
    def __init__(self):
        self.repo = UsuarioRepo()

    async def crear_usuario(self, db: AsyncSession, schema: UsuarioCrear) -> UsuarioModel:
        email_existente = await self.repo.obtener_por_email(db, schema.email_usuario)
        if email_existente:
            raise ConflictError("El email ya está en uso.")
        telefono_existente = await self.repo.obtener_por_telefono(db, schema.telefono_usuario)
        if telefono_existente:
            raise ConflictError("El teléfono ya está en uso.")
        username_existente = await self.repo.obtener_por_username(db, schema.username_usuario)
        if username_existente:
            raise ConflictError("El username ya está en uso.")
        schema.password_usuario = obtener_password_hash(schema.password_usuario)
        db_usuario = UsuarioModel(**schema.model_dump())
        return await self.repo.crear(db, db_usuario)

    async def buscar_por_email(self, db: AsyncSession, email: str) -> UsuarioModel | None:
        usuario = await self.repo.obtener_por_email(db, email)
        if not usuario:
            raise NotFoundError("Usuario")
        return usuario

    async def buscar_por_id(self, db: AsyncSession, id: int) -> UsuarioModel | None:
        usuario = await self.repo.obtener_por_id(db, id)
        if not usuario:
            raise NotFoundError("Usuario")
        return usuario

    async def buscar_por_username(self, db: AsyncSession, username: str) -> UsuarioModel | None:
        usuario = await self.repo.obtener_por_username(db, username)
        if not usuario:
            raise NotFoundError("Usuario")
        return usuario

    async def actualizar_usuario(self, db: AsyncSession, id: int, schema: UsuarioActualizar) -> UsuarioModel:
        usuario = await self.repo.obtener_por_id(db, id)
        if not usuario:
            raise NotFoundError("Usuario")
        return await self.repo.actualizar(db, id, schema.model_dump(exclude_unset=True))

    async def desactivar_usuario(self, db: AsyncSession, id: int) -> UsuarioModel | None:
        usuario = await self.repo.obtener_por_id(db, id)
        if not usuario:
            raise NotFoundError("Usuario")
        return await self.repo.desactivar_usuario(db, id)

    async def activar_usuario(self, db: AsyncSession, id: int) -> UsuarioModel | None:
        usuario = await self.repo.obtener_por_id(db, id)
        if not usuario:
            raise NotFoundError("Usuario")
        return await self.repo.activar_usuario(db, id)