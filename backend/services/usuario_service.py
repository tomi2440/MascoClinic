from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.errores import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    UnauthorizedError,
)
from backend.core.seguridad import obtener_password_hash, verificar_password
from backend.enums import TipoRol
from backend.models.usuario_model import UsuarioModel
from backend.repositories.usuario_repo import UsuarioRepo
from backend.schemas.usuario_schema import (
    UsuarioActualizar,
    UsuarioCrear,
    UsuarioRegistro,
)


class UsuarioService:
    def __init__(self):
        self.repo = UsuarioRepo()

    async def _validar_campos_unicos(
        self,
        db: AsyncSession,
        email: str | None = None,
        telefono: str | None = None,
        username: str | None = None,
        excluir_usuario_id: int | None = None,
    ) -> None:
        if email is not None:
            existente = await self.repo.obtener_por_email(db, email)
            if existente and existente.id_usuario != excluir_usuario_id:
                raise ConflictError("El email ya está en uso.")
        if telefono is not None:
            existente = await self.repo.obtener_por_telefono(db, telefono)
            if existente and existente.id_usuario != excluir_usuario_id:
                raise ConflictError("El teléfono ya está en uso.")
        if username is not None:
            existente = await self.repo.obtener_por_username(db, username)
            if existente and existente.id_usuario != excluir_usuario_id:
                raise ConflictError("El username ya está en uso.")

    async def registrar_cliente(
        self, db: AsyncSession, schema: UsuarioRegistro
    ) -> UsuarioModel:
        await self._validar_campos_unicos(
            db,
            email=schema.email_usuario,
            telefono=schema.telefono_usuario,
            username=schema.username_usuario,
        )
        datos = schema.model_dump()
        datos["password_usuario"] = obtener_password_hash(datos["password_usuario"])
        datos["role_id"] = TipoRol.CLIENTE
        db_usuario = UsuarioModel(**datos)
        try:
            return await self.repo.crear(db, db_usuario)
        except IntegrityError:
            await db.rollback()
            raise ConflictError(
                "Ya existe un usuario con el mismo email, teléfono o username."
            )

    async def crear_usuario(
        self, db: AsyncSession, schema: UsuarioCrear
    ) -> UsuarioModel:
        await self._validar_campos_unicos(
            db,
            email=schema.email_usuario,
            telefono=schema.telefono_usuario,
            username=schema.username_usuario,
        )
        datos = schema.model_dump()
        datos["password_usuario"] = obtener_password_hash(datos["password_usuario"])
        db_usuario = UsuarioModel(**datos)
        try:
            return await self.repo.crear(db, db_usuario)
        except IntegrityError:
            await db.rollback()
            raise ConflictError(
                "Ya existe un usuario con el mismo email, teléfono o username."
            )

    async def autenticar_usuario(
        self, db: AsyncSession, identificador: str, password: str
    ) -> UsuarioModel:
        usuario = await self.repo.obtener_por_username(db, identificador)
        if not usuario:
            usuario = await self.repo.obtener_por_email(db, identificador)
        if not usuario or not verificar_password(password, usuario.password_usuario):
            raise UnauthorizedError("Usuario o contraseña incorrectos.")
        if not usuario.estado_usuario:
            raise UnauthorizedError("La cuenta se encuentra desactivada.")
        return usuario

    async def listar_usuarios(self, db: AsyncSession) -> list[UsuarioModel]:
        return await self.repo.obtener_todos(db)

    async def listar_veterinarios(self, db: AsyncSession) -> list[UsuarioModel]:
        return await self.repo.obtener_por_rol(db, TipoRol.VETERINARIO)

    async def buscar_por_email(self, db: AsyncSession, email: str) -> UsuarioModel:
        usuario = await self.repo.obtener_por_email(db, email)
        if not usuario:
            raise NotFoundError("Usuario")
        return usuario

    async def buscar_por_id(
        self, db: AsyncSession, id: int, actor: UsuarioModel
    ) -> UsuarioModel:
        if actor.role_id != TipoRol.ADMIN and actor.id_usuario != id:
            raise ForbiddenError("No tienes permiso para ver este perfil.")
        usuario = await self.repo.obtener_por_id(db, id)
        if not usuario:
            raise NotFoundError("Usuario")
        return usuario

    async def buscar_por_username(
        self, db: AsyncSession, username: str
    ) -> UsuarioModel:
        usuario = await self.repo.obtener_por_username(db, username)
        if not usuario:
            raise NotFoundError("Usuario")
        return usuario

    async def actualizar_usuario(
        self,
        db: AsyncSession,
        id: int,
        schema: UsuarioActualizar,
        actor: UsuarioModel,
    ) -> UsuarioModel:
        if actor.role_id != TipoRol.ADMIN and actor.id_usuario != id:
            raise ForbiddenError("No tienes permiso para actualizar este usuario.")

        usuario = await self.repo.obtener_por_id(db, id)
        if not usuario:
            raise NotFoundError("Usuario")

        datos = schema.model_dump(exclude_unset=True, exclude_none=True)
        if not datos:
            return usuario

        if actor.role_id != TipoRol.ADMIN and "estado_usuario" in datos:
            raise ForbiddenError("Solo un administrador puede cambiar el estado.")

        await self._validar_campos_unicos(
            db,
            email=datos.get("email_usuario"),
            telefono=datos.get("telefono_usuario"),
            username=datos.get("username_usuario"),
            excluir_usuario_id=id,
        )
        try:
            actualizado = await self.repo.actualizar(db, id, datos)
        except IntegrityError:
            await db.rollback()
            raise ConflictError(
                "Ya existe un usuario con el mismo email, teléfono o username."
            )
        if not actualizado:
            raise NotFoundError("Usuario")
        return actualizado

    async def desactivar_usuario(self, db: AsyncSession, id: int) -> UsuarioModel:
        usuario = await self.repo.obtener_por_id(db, id)
        if not usuario:
            raise NotFoundError("Usuario")
        desactivado = await self.repo.desactivar_usuario(db, id)
        if not desactivado:
            raise NotFoundError("Usuario")
        return desactivado

    async def activar_usuario(self, db: AsyncSession, id: int) -> UsuarioModel:
        usuario = await self.repo.obtener_por_id(db, id)
        if not usuario:
            raise NotFoundError("Usuario")
        activado = await self.repo.activar_usuario(db, id)
        if not activado:
            raise NotFoundError("Usuario")
        return activado
