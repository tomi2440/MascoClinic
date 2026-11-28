from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.errores import ConflictError, ForbiddenError, NotFoundError
from backend.enums import EstadoCita, TipoRol
from backend.models.registro_medico_model import RegistroMedicoModel
from backend.models.usuario_model import UsuarioModel
from backend.repositories.cita_repo import CitaRepo
from backend.repositories.mascota_repo import MascotaRepo
from backend.repositories.registro_medico_repo import RegistroMedicoRepo
from backend.schemas.registro_medico_schema import (
    RegistroMedicoActualizar,
    RegistroMedicoInicial,
)


class RegistroMedicoService:
    def __init__(self):
        self.repo = RegistroMedicoRepo()
        self.cita_repo = CitaRepo()
        self.mascota_repo = MascotaRepo()

    async def crear_registro(
        self,
        db: AsyncSession,
        schema: RegistroMedicoInicial,
        actor: UsuarioModel,
    ) -> RegistroMedicoModel:
        cita = await self.cita_repo.obtener_por_id(db, schema.id_cita)
        if not cita:
            raise NotFoundError("Cita")

        if (
            actor.role_id != TipoRol.ADMIN
            and cita.id_veterinario != actor.id_usuario
        ):
            raise ForbiddenError(
                "Solo el veterinario asignado a la cita puede registrar el historial médico."
            )

        if cita.estado_cita != EstadoCita.CONFIRMADA:
            raise ConflictError(
                "Solo se puede crear un registro médico para una cita confirmada."
            )

        registro_existente = await self.repo.obtener_por_cita(db, schema.id_cita)
        if registro_existente:
            raise ConflictError("Esta cita ya tiene un registro médico asociado.")

        db_registro = RegistroMedicoModel(**schema.model_dump())
        db.add(db_registro)
        cita.estado_cita = EstadoCita.COMPLETADA
        cita.fecha_propuesta = None
        cita.propuesta_por_id = None
        try:
            await db.commit()
        except IntegrityError:
            await db.rollback()
            raise ConflictError("Esta cita ya tiene un registro médico asociado.")
        await db.refresh(db_registro)
        return db_registro

    async def obtener_registro_por_cita(
        self, db: AsyncSession, id_cita: int, actor: UsuarioModel
    ) -> RegistroMedicoModel:
        cita = await self.cita_repo.obtener_por_id(db, id_cita)
        if not cita:
            raise NotFoundError("Cita")

        if (
            actor.role_id not in (TipoRol.ADMIN, TipoRol.VETERINARIO)
            and cita.id_usuario != actor.id_usuario
        ):
            raise ForbiddenError("No tienes permiso para ver este registro médico.")

        solo_activos = actor.role_id not in (TipoRol.ADMIN, TipoRol.VETERINARIO)
        registro = await self.repo.obtener_por_cita(
            db, id_cita, solo_activos=solo_activos
        )
        if not registro:
            raise NotFoundError("Registro médico")
        return registro

    async def obtener_historial_por_mascota(
        self, db: AsyncSession, id_mascota: int, actor: UsuarioModel
    ) -> list[RegistroMedicoModel]:
        mascota = await self.mascota_repo.obtener_por_id(db, id_mascota)
        if not mascota:
            raise NotFoundError("Mascota")

        if (
            actor.role_id not in (TipoRol.ADMIN, TipoRol.VETERINARIO)
            and mascota.id_usuario != actor.id_usuario
        ):
            raise ForbiddenError(
                "No tienes permiso para ver el historial médico de esta mascota."
            )

        return await self.repo.obtener_por_mascota(db, id_mascota)

    async def actualizar_registro(
        self,
        db: AsyncSession,
        id_registro: int,
        schema: RegistroMedicoActualizar,
        actor: UsuarioModel,
    ) -> RegistroMedicoModel:
        registro = await self.repo.obtener_por_id(db, id_registro)
        if not registro:
            raise NotFoundError("Registro médico")

        cita = await self.cita_repo.obtener_por_id(db, registro.id_cita)
        if (
            actor.role_id != TipoRol.ADMIN
            and cita
            and cita.id_veterinario != actor.id_usuario
        ):
            raise ForbiddenError(
                "Solo el veterinario asignado o un administrador puede editar este registro."
            )

        datos = schema.model_dump(exclude_unset=True, exclude_none=True)
        if not datos:
            return registro

        actualizado = await self.repo.actualizar(db, id_registro, datos)
        if not actualizado:
            raise NotFoundError("Registro médico")
        return actualizado
