from datetime import datetime, timedelta, timezone
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.errores import ForbiddenError, NotFoundError
from backend.enums import TipoNotificacion, TipoRol
from backend.models.notificacion_model import NotificacionModel
from backend.models.producto_tienda_model import ProductoTiendaModel
from backend.models.usuario_model import UsuarioModel
from backend.repositories.cita_repo import CitaRepo
from backend.repositories.notificacion_repo import NotificacionRepo
from backend.repositories.usuario_repo import UsuarioRepo


class NotificacionService:
    def __init__(self):
        self.repo = NotificacionRepo()
        self.usuario_repo = UsuarioRepo()
        self.cita_repo = CitaRepo()

    async def crear_notificacion(
        self,
        db: AsyncSession,
        usuario_id: int,
        tipo: TipoNotificacion,
        mensaje: str,
        commit: bool = True,
    ) -> NotificacionModel:
        notificacion = NotificacionModel(
            id_usuario=usuario_id,
            tipo=tipo,
            mensaje=mensaje[:255],
        )
        if commit:
            return await self.repo.crear(db, notificacion)
        db.add(notificacion)
        return notificacion

    async def notificar_finanzas_stock(
        self,
        db: AsyncSession,
        producto: ProductoTiendaModel,
        commit: bool = False,
    ) -> None:
        if producto.stock_producto == 0:
            tipo = TipoNotificacion.STOCK_AGOTADO
            mensaje = (
                f"Producto agotado: '{producto.nombre_producto}' "
                f"(ID {producto.producto_id}) se quedó sin stock."
            )
        elif producto.stock_producto <= producto.stock_minimo:
            tipo = TipoNotificacion.STOCK_BAJO
            mensaje = (
                f"Stock bajo: '{producto.nombre_producto}' "
                f"(ID {producto.producto_id}) tiene {producto.stock_producto} unidades "
                f"(mínimo: {producto.stock_minimo})."
            )
        else:
            return

        usuarios_finanzas = await self.usuario_repo.obtener_por_rol(
            db, TipoRol.FINANZAS
        )
        for usuario in usuarios_finanzas:
            await self.crear_notificacion(
                db, usuario.id_usuario, tipo, mensaje, commit=commit
            )

    async def listar_notificaciones_usuario(
        self, db: AsyncSession, actor: UsuarioModel
    ) -> list[NotificacionModel]:
        # Genera recordatorios automáticos para citas en las próximas 24 horas
        if actor.role_id in (TipoRol.CLIENTE, TipoRol.VETERINARIO):
            ahora = datetime.now(timezone.utc)
            hasta = ahora + timedelta(hours=24)
            citas_proximas = await self.cita_repo.obtener_citas_proximas(
                db,
                actor.id_usuario,
                es_veterinario=(actor.role_id == TipoRol.VETERINARIO),
                desde=ahora,
                hasta=hasta,
            )
            creadas = False
            for cita in citas_proximas:
                fecha_str = cita.fecha_hora_cita.strftime("%Y-%m-%d %H:%M")
                mensaje = (
                    f"Recordatorio: tienes la cita #{cita.id_cita} "
                    f"programada para el {fecha_str}."
                )
                ya_existe = await self.repo.existe_notificacion(
                    db,
                    actor.id_usuario,
                    TipoNotificacion.RECORDATORIO_CITA,
                    mensaje,
                )
                if not ya_existe:
                    await self.crear_notificacion(
                        db,
                        actor.id_usuario,
                        TipoNotificacion.RECORDATORIO_CITA,
                        mensaje,
                        commit=False,
                    )
                    creadas = True
            if creadas:
                await db.commit()

        return await self.repo.obtener_por_usuario(db, actor.id_usuario)

    async def marcar_leida(
        self, db: AsyncSession, id_notificacion: int, actor: UsuarioModel
    ) -> NotificacionModel:
        notificacion = await self.repo.obtener_por_id(db, id_notificacion)
        if not notificacion:
            raise NotFoundError("Notificación")
        if (
            notificacion.id_usuario != actor.id_usuario
            and actor.role_id != TipoRol.ADMIN
        ):
            raise ForbiddenError("No puedes modificar notificaciones de otro usuario.")
        actualizada = await self.repo.marcar_leida(db, id_notificacion)
        if not actualizada:
            raise NotFoundError("Notificación")
        return actualizada

    async def marcar_todas_leidas(
        self, db: AsyncSession, actor: UsuarioModel
    ) -> dict:
        await self.repo.marcar_todas_leidas(db, actor.id_usuario)
        return {"mensaje": "Todas las notificaciones fueron marcadas como leídas."}
