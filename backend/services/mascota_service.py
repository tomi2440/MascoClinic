from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.errores import ForbiddenError, NotFoundError
from backend.enums import TipoRol
from backend.models.mascota_model import MascotaModel
from backend.models.usuario_model import UsuarioModel
from backend.repositories.mascota_repo import MascotaRepo
from backend.repositories.usuario_repo import UsuarioRepo
from backend.schemas.mascota_schema import MascotaActualizar, MascotaInicial


class MascotaService:
    def __init__(self):
        self.repo = MascotaRepo()
        self.usuario_repo = UsuarioRepo()

    async def crear_mascota(
        self, db: AsyncSession, schema: MascotaInicial, actor: UsuarioModel
    ) -> MascotaModel:
        if actor.role_id == TipoRol.ADMIN and schema.id_usuario is not None:
            propietario_id = schema.id_usuario
        else:
            propietario_id = actor.id_usuario

        persona = await self.usuario_repo.obtener_por_id(db, propietario_id)
        if not persona:
            raise NotFoundError("Usuario")

        datos = schema.model_dump()
        datos["id_usuario"] = propietario_id
        db_mascota = MascotaModel(**datos)
        return await self.repo.crear(db, db_mascota)

    async def obtener_mascota_por_id(
        self, db: AsyncSession, id_mascota: int, actor: UsuarioModel
    ) -> MascotaModel:
        mascota = await self.repo.obtener_por_id(db, id_mascota)
        if not mascota:
            raise NotFoundError("Mascota")
        if (
            actor.role_id not in (TipoRol.ADMIN, TipoRol.VETERINARIO)
            and mascota.id_usuario != actor.id_usuario
        ):
            raise ForbiddenError("No tienes permiso para ver esta mascota.")
        return mascota

    async def actualizar_mascota(
        self,
        db: AsyncSession,
        id_mascota: int,
        schema: MascotaActualizar,
        actor: UsuarioModel,
    ) -> MascotaModel:
        mascota = await self.repo.obtener_por_id(db, id_mascota)
        if not mascota:
            raise NotFoundError("Mascota")
        if (
            actor.role_id != TipoRol.ADMIN
            and mascota.id_usuario != actor.id_usuario
        ):
            raise ForbiddenError("Solo el propietario o un administrador puede editar esta mascota.")
        datos = schema.model_dump(exclude_unset=True, exclude_none=True)
        if not datos:
            return mascota

        actualizada = await self.repo.actualizar(db, id_mascota, datos)
        if not actualizada:
            raise NotFoundError("Mascota")
        return actualizada

    async def listar_mascotas_por_usuario(
        self, db: AsyncSession, usuario_id: int, actor: UsuarioModel
    ) -> list[MascotaModel]:
        if (
            actor.role_id not in (TipoRol.ADMIN, TipoRol.VETERINARIO)
            and actor.id_usuario != usuario_id
        ):
            raise ForbiddenError("No tienes permiso para ver las mascotas de otro usuario.")
        usuario = await self.usuario_repo.obtener_por_id(db, usuario_id)
        if not usuario:
            raise NotFoundError("Usuario")
        return await self.repo.obtener_por_usuario(db, usuario_id)

    async def desactivar_mascota(
        self, db: AsyncSession, id_mascota: int, actor: UsuarioModel
    ) -> MascotaModel:
        mascota = await self.repo.obtener_por_id(db, id_mascota)
        if not mascota:
            raise NotFoundError("Mascota")
        if (
            actor.role_id != TipoRol.ADMIN
            and mascota.id_usuario != actor.id_usuario
        ):
            raise ForbiddenError("Solo el propietario o un administrador puede desactivar esta mascota.")
        desactivada = await self.repo.desactivar_mascota(db, id_mascota)
        if not desactivada:
            raise NotFoundError("Mascota")
        return desactivada

    async def activar_mascota(
        self, db: AsyncSession, id_mascota: int, actor: UsuarioModel
    ) -> MascotaModel:
        mascota = await self.repo.obtener_por_id(db, id_mascota)
        if not mascota:
            raise NotFoundError("Mascota")
        if (
            actor.role_id != TipoRol.ADMIN
            and mascota.id_usuario != actor.id_usuario
        ):
            raise ForbiddenError("Solo el propietario o un administrador puede activar esta mascota.")
        activada = await self.repo.activar_mascota(db, id_mascota)
        if not activada:
            raise NotFoundError("Mascota")
        return activada
