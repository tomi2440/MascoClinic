from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.errores import BadRequestError, ForbiddenError, NotFoundError
from backend.enums import TipoMovimiento, TipoRol
from backend.models.detalle_venta_model import DetalleVentaModel
from backend.models.movimiento_inventario_model import MovimientoInventarioModel
from backend.models.usuario_model import UsuarioModel
from backend.models.venta_model import VentaModel
from backend.repositories.movimiento_inventario_repo import MovimientoInventarioRepo
from backend.repositories.producto_tienda_repo import ProductoTiendaRepo
from backend.repositories.usuario_repo import UsuarioRepo
from backend.repositories.venta_repo import VentaRepo
from backend.schemas.venta_schema import ResumenFinancieroSalida, VentaCrear
from backend.services.notificacion_service import NotificacionService


class VentaService:
    def __init__(self):
        self.venta_repo = VentaRepo()
        self.producto_repo = ProductoTiendaRepo()
        self.usuario_repo = UsuarioRepo()
        self.movimiento_repo = MovimientoInventarioRepo()
        self.notificacion_service = NotificacionService()

    async def procesar_compra(
        self, db: AsyncSession, schema: VentaCrear, actor: UsuarioModel
    ) -> VentaModel:
        if (
            actor.role_id in (TipoRol.ADMIN, TipoRol.FINANZAS)
            and schema.usuario_id is not None
        ):
            comprador_id = schema.usuario_id
        else:
            comprador_id = actor.id_usuario

        comprador = await self.usuario_repo.obtener_por_id(db, comprador_id)
        if not comprador or not comprador.estado_usuario:
            raise NotFoundError("Usuario")

        # Agrupamos cantidades si el mismo producto viene repetido en el carrito
        cantidades_por_producto: dict[int, int] = {}
        for item in schema.detalles:
            cantidades_por_producto[item.producto_id] = (
                cantidades_por_producto.get(item.producto_id, 0) + item.cantidad
            )

        total_venta = Decimal("0.00")
        detalles_modelos: list[DetalleVentaModel] = []
        productos_actualizados = []

        for producto_id in sorted(cantidades_por_producto.keys()):
            cantidad = cantidades_por_producto[producto_id]
            producto = await self.producto_repo.obtener_por_id_con_bloqueo(
                db, producto_id
            )

            if not producto or not producto.estado_producto:
                raise BadRequestError(
                    f"El producto ID {producto_id} no existe o está inactivo."
                )

            if producto.stock_producto < cantidad:
                raise BadRequestError(
                    f"Stock insuficiente para '{producto.nombre_producto}'. "
                    f"Solicitó {cantidad}, pero solo quedan {producto.stock_producto}."
                )

            producto.stock_producto -= cantidad
            precio_unitario = Decimal(str(producto.precio_producto))
            total_venta += precio_unitario * cantidad

            detalles_modelos.append(
                DetalleVentaModel(
                    producto_id=producto.producto_id,
                    cantidad=cantidad,
                    precio_unitario=precio_unitario,
                )
            )
            productos_actualizados.append((producto, cantidad))

        nueva_venta = VentaModel(
            usuario_id=comprador_id,
            total_venta=total_venta,
            detalle_ventas=detalles_modelos,
        )
        db.add(nueva_venta)
        await db.flush()

        for producto, cantidad in productos_actualizados:
            db.add(
                MovimientoInventarioModel(
                    producto_id=producto.producto_id,
                    usuario_id=actor.id_usuario,
                    tipo_movimiento=TipoMovimiento.SALIDA,
                    cantidad=cantidad,
                    motivo=f"Venta #{nueva_venta.venta_id}",
                )
            )
            await self.notificacion_service.notificar_finanzas_stock(
                db, producto, commit=False
            )

        await db.commit()
        venta_guardada = await self.venta_repo.obtener_por_id(db, nueva_venta.venta_id)
        if not venta_guardada:
            raise NotFoundError("Venta")
        return venta_guardada

    async def obtener_venta_por_id(
        self, db: AsyncSession, venta_id: int, actor: UsuarioModel
    ) -> VentaModel:
        venta = await self.venta_repo.obtener_por_id(db, venta_id)
        if not venta:
            raise NotFoundError("Venta")
        if (
            actor.role_id not in (TipoRol.ADMIN, TipoRol.FINANZAS)
            and venta.usuario_id != actor.id_usuario
        ):
            raise ForbiddenError("No tienes permiso para ver esta venta.")
        return venta

    async def obtener_historial_usuario(
        self, db: AsyncSession, usuario_id: int, actor: UsuarioModel
    ) -> list[VentaModel]:
        if (
            actor.role_id not in (TipoRol.ADMIN, TipoRol.FINANZAS)
            and actor.id_usuario != usuario_id
        ):
            raise ForbiddenError(
                "No tienes permiso para ver el historial de ventas de otro usuario."
            )
        return await self.venta_repo.obtener_ventas_por_usuario(db, usuario_id)

    async def anular_venta(
        self, db: AsyncSession, venta_id: int, actor: UsuarioModel
    ) -> VentaModel:
        venta = await self.venta_repo.obtener_por_id(db, venta_id)
        if not venta:
            raise NotFoundError("Venta")
        if not venta.estado_venta:
            raise BadRequestError("La venta ya se encuentra anulada.")

        for detalle in venta.detalle_ventas:
            producto = await self.producto_repo.obtener_por_id_con_bloqueo(
                db, detalle.producto_id
            )
            if producto:
                producto.stock_producto += detalle.cantidad
                db.add(
                    MovimientoInventarioModel(
                        producto_id=producto.producto_id,
                        usuario_id=actor.id_usuario,
                        tipo_movimiento=TipoMovimiento.ANULACION,
                        cantidad=detalle.cantidad,
                        motivo=f"Anulación de venta #{venta.venta_id}",
                    )
                )

        venta.estado_venta = False
        await db.commit()
        venta_anulada = await self.venta_repo.obtener_por_id(db, venta_id)
        if not venta_anulada:
            raise NotFoundError("Venta")
        return venta_anulada

    async def obtener_movimientos_inventario(
        self, db: AsyncSession
    ) -> list[MovimientoInventarioModel]:
        return await self.movimiento_repo.obtener_todos_ordenados(db)

    async def obtener_resumen_financiero(
        self, db: AsyncSession
    ) -> ResumenFinancieroSalida:
        ventas = await self.venta_repo.obtener_todas(db)
        movimientos = await self.movimiento_repo.obtener_todos_ordenados(db)
        alertas = await self.producto_repo.obtener_productos_alerta_stock(db)

        ventas_activas = [v for v in ventas if v.estado_venta]
        ventas_anuladas = [v for v in ventas if not v.estado_venta]
        ingresos_totales = sum(
            (Decimal(str(v.total_venta)) for v in ventas_activas), Decimal("0.00")
        )
        total_entradas = sum(
            m.cantidad
            for m in movimientos
            if m.tipo_movimiento in (TipoMovimiento.ENTRADA, TipoMovimiento.ANULACION)
        )
        total_salidas = sum(
            m.cantidad
            for m in movimientos
            if m.tipo_movimiento == TipoMovimiento.SALIDA
        )
        productos_agotados = sum(1 for p in alertas if p.stock_producto == 0)
        productos_stock_bajo = sum(1 for p in alertas if p.stock_producto > 0)

        return ResumenFinancieroSalida(
            total_ventas_activas=len(ventas_activas),
            total_ventas_anuladas=len(ventas_anuladas),
            ingresos_totales=ingresos_totales,
            total_entradas_stock=total_entradas,
            total_salidas_stock=total_salidas,
            productos_stock_bajo=productos_stock_bajo,
            productos_agotados=productos_agotados,
        )
