from datetime import date, datetime, timedelta, timezone
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.errores import (
    BadRequestError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
)
from backend.database import settings
from backend.enums import EstadoCita, TipoNotificacion, TipoRol
from backend.models.cita_model import CitaModel
from backend.models.usuario_model import UsuarioModel
from backend.repositories.cita_repo import CitaRepo, normalizar_utc
from backend.repositories.mascota_repo import MascotaRepo
from backend.repositories.usuario_repo import UsuarioRepo
from backend.schemas.cita_schema import (
    CitaActualizar,
    CitaCancelar,
    CitaCrear,
    CitaProponerFecha,
    HorarioDisponibleSalida,
)
from backend.services.notificacion_service import NotificacionService


class CitaService:
    def __init__(self):
        self.repo = CitaRepo()
        self.usuario_repo = UsuarioRepo()
        self.mascota_repo = MascotaRepo()
        self.notificacion_service = NotificacionService()

    async def _validar_fecha_futura(self, fecha_hora: datetime) -> datetime:
        fecha_utc = normalizar_utc(fecha_hora)
        if fecha_utc <= datetime.now(timezone.utc):
            raise BadRequestError("La fecha y hora de la cita debe estar en el futuro.")
        return fecha_utc

    async def _validar_veterinario(
        self, db: AsyncSession, veterinario_id: int
    ) -> UsuarioModel:
        veterinario = await self.usuario_repo.obtener_por_id(db, veterinario_id)
        if not veterinario or not veterinario.estado_usuario:
            raise NotFoundError("Veterinario")
        if veterinario.role_id != TipoRol.VETERINARIO:
            raise BadRequestError("El usuario asignado no tiene el rol de veterinario.")
        return veterinario

    async def _validar_solapamientos(
        self,
        db: AsyncSession,
        fecha_utc: datetime,
        usuario_id: int,
        mascota_id: int,
        veterinario_id: int | None,
        excluir_cita_id: int | None = None,
    ) -> None:
        duracion = settings.cita_duracion_minutos

        if veterinario_id is not None:
            choque_vet = await self.repo.existe_solapamiento(
                db,
                fecha_utc,
                duracion,
                veterinario_id=veterinario_id,
                excluir_cita_id=excluir_cita_id,
            )
            if choque_vet:
                raise ConflictError(
                    "El veterinario ya tiene una cita programada en ese bloque horario."
                )

        choque_cliente = await self.repo.existe_solapamiento(
            db,
            fecha_utc,
            duracion,
            usuario_id=usuario_id,
            excluir_cita_id=excluir_cita_id,
        )
        if choque_cliente:
            raise ConflictError(
                "El cliente ya tiene otra cita reservada en ese bloque horario."
            )

        choque_mascota = await self.repo.existe_solapamiento(
            db,
            fecha_utc,
            duracion,
            mascota_id=mascota_id,
            excluir_cita_id=excluir_cita_id,
        )
        if choque_mascota:
            raise ConflictError(
                "La mascota ya tiene una cita programada en ese bloque horario."
            )

    async def crear_cita(
        self, db: AsyncSession, schema: CitaCrear, actor: UsuarioModel
    ) -> CitaModel:
        if actor.role_id == TipoRol.ADMIN and schema.id_usuario is not None:
            cliente_id = schema.id_usuario
        else:
            cliente_id = actor.id_usuario

        persona = await self.usuario_repo.obtener_por_id(db, cliente_id)
        if not persona or not persona.estado_usuario:
            raise NotFoundError("Usuario")

        mascota = await self.mascota_repo.obtener_por_id(db, schema.id_mascota)
        if not mascota or not mascota.estado_mascota:
            raise NotFoundError("Mascota")
        if mascota.id_usuario != cliente_id:
            raise ForbiddenError("La mascota seleccionada no pertenece al usuario.")

        veterinario = await self._validar_veterinario(db, schema.id_veterinario)
        fecha_utc = await self._validar_fecha_futura(schema.fecha_hora_cita)

        await self._validar_solapamientos(
            db,
            fecha_utc=fecha_utc,
            usuario_id=cliente_id,
            mascota_id=schema.id_mascota,
            veterinario_id=veterinario.id_usuario,
        )

        db_cita = CitaModel(
            fecha_hora_cita=fecha_utc,
            motivo_cita=schema.motivo_cita,
            id_mascota=schema.id_mascota,
            id_usuario=cliente_id,
            id_veterinario=veterinario.id_usuario,
        )
        db.add(db_cita)
        await db.flush()

        await self.notificacion_service.crear_notificacion(
            db,
            veterinario.id_usuario,
            TipoNotificacion.CITA_PENDIENTE,
            (
                f"Nueva solicitud de cita #{db_cita.id_cita} para "
                f"{fecha_utc.strftime('%Y-%m-%d %H:%M')} ({schema.motivo_cita})."
            ),
            commit=False,
        )
        await db.commit()
        await db.refresh(db_cita)
        return db_cita

    async def obtener_disponibilidad(
        self, db: AsyncSession, veterinario_id: int, fecha: date
    ) -> HorarioDisponibleSalida:
        await self._validar_veterinario(db, veterinario_id)
        citas_dia = await self.repo.obtener_citas_dia_veterinario(
            db, veterinario_id, fecha
        )
        duracion = settings.cita_duracion_minutos
        ventana = timedelta(minutes=duracion)

        horarios_disponibles: list[str] = []
        horarios_ocupados: list[str] = []

        ahora_utc = datetime.now(timezone.utc)
        cursor = datetime(fecha.year, fecha.month, fecha.day, 8, 0, tzinfo=timezone.utc)
        fin_jornada = datetime(
            fecha.year, fecha.month, fecha.day, 18, 0, tzinfo=timezone.utc
        )

        while cursor < fin_jornada:
            ocupado = any(
                abs(normalizar_utc(cita.fecha_hora_cita) - cursor) < ventana
                for cita in citas_dia
            )
            etiqueta = cursor.strftime("%H:%M")
            if ocupado:
                horarios_ocupados.append(etiqueta)
            elif cursor > ahora_utc:
                horarios_disponibles.append(etiqueta)
            cursor += ventana

        return HorarioDisponibleSalida(
            fecha=fecha,
            id_veterinario=veterinario_id,
            horarios_disponibles=horarios_disponibles,
            horarios_ocupados=horarios_ocupados,
        )

    async def listar_citas_dia(
        self, db: AsyncSession, fecha: date, actor: UsuarioModel
    ) -> list[CitaModel]:
        veterinario_id = (
            actor.id_usuario if actor.role_id == TipoRol.VETERINARIO else None
        )
        return await self.repo.obtener_citas_dia(
            db, fecha, veterinario_id=veterinario_id
        )

    async def listar_citas_pendientes(
        self, db: AsyncSession, actor: UsuarioModel
    ) -> list[CitaModel]:
        pendientes = await self.repo.obtener_citas_pendientes(db)
        if actor.role_id == TipoRol.VETERINARIO:
            return [c for c in pendientes if c.id_veterinario == actor.id_usuario]
        return pendientes

    async def listar_citas_por_usuario(
        self, db: AsyncSession, usuario_id: int, actor: UsuarioModel
    ) -> list[CitaModel]:
        if actor.role_id != TipoRol.ADMIN and actor.id_usuario != usuario_id:
            raise ForbiddenError("No tienes permiso para ver las citas de otro usuario.")
        return await self.repo.obtener_citas_por_usuario(db, usuario_id)

    async def listar_citas_por_veterinario(
        self, db: AsyncSession, veterinario_id: int, actor: UsuarioModel
    ) -> list[CitaModel]:
        if (
            actor.role_id not in (TipoRol.ADMIN,)
            and actor.id_usuario != veterinario_id
        ):
            raise ForbiddenError("No tienes permiso para ver la agenda de otro veterinario.")
        return await self.repo.obtener_citas_por_veterinario(db, veterinario_id)

    async def confirmar_cita(
        self, db: AsyncSession, id: int, actor: UsuarioModel
    ) -> CitaModel:
        cita = await self.repo.obtener_por_id(db, id)
        if not cita:
            raise NotFoundError("Cita")
        if (
            actor.role_id != TipoRol.ADMIN
            and cita.id_veterinario != actor.id_usuario
        ):
            raise ForbiddenError("Solo el veterinario asignado puede confirmar esta cita.")
        if cita.estado_cita != EstadoCita.PENDIENTE:
            raise ConflictError("Solo se pueden confirmar citas pendientes.")

        cita.estado_cita = EstadoCita.CONFIRMADA
        cita.fecha_propuesta = None
        cita.propuesta_por_id = None
        await self.notificacion_service.crear_notificacion(
            db,
            cita.id_usuario,
            TipoNotificacion.CITA_CONFIRMADA,
            f"Tu cita #{cita.id_cita} ha sido confirmada por el veterinario.",
            commit=False,
        )
        await db.commit()
        await db.refresh(cita)
        return cita

    async def cancelar_cita(
        self,
        db: AsyncSession,
        id: int,
        schema: CitaCancelar,
        actor: UsuarioModel,
    ) -> CitaModel:
        cita = await self.repo.obtener_por_id(db, id)
        if not cita:
            raise NotFoundError("Cita")

        es_participante = actor.id_usuario in (cita.id_usuario, cita.id_veterinario)
        if actor.role_id != TipoRol.ADMIN and not es_participante:
            raise ForbiddenError("No tienes permiso para cancelar esta cita.")

        if cita.estado_cita not in (EstadoCita.PENDIENTE, EstadoCita.CONFIRMADA):
            raise ConflictError(
                "Solo se pueden cancelar citas pendientes o confirmadas."
            )

        cita.estado_cita = EstadoCita.CANCELADA
        cita.motivo_cancelacion = schema.motivo_cancelacion

        tipo_notif = TipoNotificacion.CITA_CANCELADA
        if schema.fecha_propuesta is not None:
            fecha_prop_utc = await self._validar_fecha_futura(schema.fecha_propuesta)
            cita.fecha_propuesta = fecha_prop_utc
            cita.propuesta_por_id = actor.id_usuario
            tipo_notif = TipoNotificacion.CITA_REPROGRAMACION
            texto_extra = (
                f" Se propuso nueva fecha: "
                f"{fecha_prop_utc.strftime('%Y-%m-%d %H:%M')}."
            )
        else:
            cita.fecha_propuesta = None
            cita.propuesta_por_id = None
            texto_extra = ""

        destinatario_id = (
            cita.id_veterinario
            if actor.id_usuario == cita.id_usuario
            else cita.id_usuario
        )
        if destinatario_id is not None:
            await self.notificacion_service.crear_notificacion(
                db,
                destinatario_id,
                tipo_notif,
                (
                    f"La cita #{cita.id_cita} fue cancelada. "
                    f"Motivo: {schema.motivo_cancelacion}.{texto_extra}"
                ),
                commit=False,
            )

        await db.commit()
        await db.refresh(cita)
        return cita

    async def proponer_reprogramacion(
        self,
        db: AsyncSession,
        id: int,
        schema: CitaProponerFecha,
        actor: UsuarioModel,
    ) -> CitaModel:
        cita = await self.repo.obtener_por_id(db, id)
        if not cita:
            raise NotFoundError("Cita")

        es_participante = actor.id_usuario in (cita.id_usuario, cita.id_veterinario)
        if actor.role_id != TipoRol.ADMIN and not es_participante:
            raise ForbiddenError("No tienes permiso para reprogramar esta cita.")

        if cita.estado_cita == EstadoCita.COMPLETADA:
            raise ConflictError("No se puede reprogramar una cita completada.")

        fecha_prop_utc = await self._validar_fecha_futura(schema.fecha_propuesta)
        cita.fecha_propuesta = fecha_prop_utc
        cita.propuesta_por_id = actor.id_usuario
        if schema.motivo_cancelacion:
            cita.motivo_cancelacion = schema.motivo_cancelacion

        destinatario_id = (
            cita.id_veterinario
            if actor.id_usuario == cita.id_usuario
            else cita.id_usuario
        )
        if destinatario_id is not None:
            await self.notificacion_service.crear_notificacion(
                db,
                destinatario_id,
                TipoNotificacion.CITA_REPROGRAMACION,
                (
                    f"Se propuso reprogramar la cita #{cita.id_cita} para "
                    f"{fecha_prop_utc.strftime('%Y-%m-%d %H:%M')}."
                ),
                commit=False,
            )

        await db.commit()
        await db.refresh(cita)
        return cita

    async def aceptar_reprogramacion(
        self, db: AsyncSession, id: int, actor: UsuarioModel
    ) -> CitaModel:
        cita = await self.repo.obtener_por_id(db, id)
        if not cita:
            raise NotFoundError("Cita")

        es_participante = actor.id_usuario in (cita.id_usuario, cita.id_veterinario)
        if actor.role_id != TipoRol.ADMIN and not es_participante:
            raise ForbiddenError("No tienes permiso para aceptar esta reprogramación.")

        if cita.estado_cita == EstadoCita.COMPLETADA:
            raise ConflictError("No se puede reprogramar una cita completada.")

        if cita.fecha_propuesta is None:
            raise BadRequestError("Esta cita no tiene una fecha propuesta pendiente.")

        if (
            actor.role_id != TipoRol.ADMIN
            and cita.propuesta_por_id == actor.id_usuario
        ):
            raise ForbiddenError(
                "La reprogramación debe ser aceptada por la otra parte."
            )

        nueva_fecha_utc = await self._validar_fecha_futura(cita.fecha_propuesta)
        await self._validar_solapamientos(
            db,
            fecha_utc=nueva_fecha_utc,
            usuario_id=cita.id_usuario,
            mascota_id=cita.id_mascota,
            veterinario_id=cita.id_veterinario,
            excluir_cita_id=cita.id_cita,
        )

        proponente_id = cita.propuesta_por_id
        cita.fecha_hora_cita = nueva_fecha_utc
        cita.estado_cita = EstadoCita.CONFIRMADA
        cita.motivo_cancelacion = None
        cita.fecha_propuesta = None
        cita.propuesta_por_id = None

        if proponente_id is not None:
            await self.notificacion_service.crear_notificacion(
                db,
                proponente_id,
                TipoNotificacion.CITA_CONFIRMADA,
                (
                    f"La nueva fecha para la cita #{cita.id_cita} "
                    f"({nueva_fecha_utc.strftime('%Y-%m-%d %H:%M')}) fue aceptada."
                ),
                commit=False,
            )

        await db.commit()
        await db.refresh(cita)
        return cita

    async def actualizar_cita(
        self,
        db: AsyncSession,
        id: int,
        schema: CitaActualizar,
        actor: UsuarioModel,
    ) -> CitaModel:
        cita = await self.repo.obtener_por_id(db, id)
        if not cita:
            raise NotFoundError("Cita")

        if actor.role_id != TipoRol.ADMIN and cita.id_usuario != actor.id_usuario:
            raise ForbiddenError("Solo el cliente solicitante o un administrador puede editar esta cita.")

        if cita.estado_cita != EstadoCita.PENDIENTE:
            raise ConflictError("Solo se pueden actualizar citas pendientes.")

        datos = schema.model_dump(exclude_unset=True, exclude_none=True)
        if not datos:
            return cita

        nueva_fecha = normalizar_utc(
            datos.get("fecha_hora_cita", cita.fecha_hora_cita)
        )
        nuevo_vet = datos.get("id_veterinario", cita.id_veterinario)
        nueva_mascota = datos.get("id_mascota", cita.id_mascota)

        if "fecha_hora_cita" in datos:
            nueva_fecha = await self._validar_fecha_futura(datos["fecha_hora_cita"])
            datos["fecha_hora_cita"] = nueva_fecha

        if "id_veterinario" in datos and nuevo_vet is not None:
            await self._validar_veterinario(db, nuevo_vet)

        if "id_mascota" in datos:
            mascota = await self.mascota_repo.obtener_por_id(db, nueva_mascota)
            if not mascota or not mascota.estado_mascota:
                raise NotFoundError("Mascota")
            if mascota.id_usuario != cita.id_usuario:
                raise ForbiddenError("La mascota seleccionada no pertenece al usuario.")

        if any(
            campo in datos
            for campo in ("fecha_hora_cita", "id_veterinario", "id_mascota")
        ):
            await self._validar_solapamientos(
                db,
                fecha_utc=nueva_fecha,
                usuario_id=cita.id_usuario,
                mascota_id=nueva_mascota,
                veterinario_id=nuevo_vet,
                excluir_cita_id=cita.id_cita,
            )

        actualizada = await self.repo.actualizar(db, id, datos)
        if not actualizada:
            raise NotFoundError("Cita")
        return actualizada
