from backend.repositories.venta_repo import VentaRepo
from backend.repositories.producto_tienda_repo import ProductoTiendaRepo
from backend.models.venta_model import VentaModel
from backend.models.detalle_venta_model import DetalleVentaModel
from backend.schemas.venta_schema import VentaCrear
from backend.core.errores import NotFoundError, BadRequestError
from sqlalchemy.ext.asyncio import AsyncSession


class VentaService:
    def __init__(self):
        self.venta_repo = VentaRepo()
        self.producto_repo = ProductoTiendaRepo()

    async def procesar_compra(self, db: AsyncSession, schema: VentaCrear) -> VentaModel:
        """
        Este método reemplaza al 'crear' tradicional, porque una venta
        requiere mucha lógica de negocio antes de guardarse.
        """
        total_venta = 0.0
        detalles_modelos = []

        # 1. Recorremos el "carrito de compras" que envía el frontend
        for item in schema.detalles:
            # Buscamos el producto en la base de datos
            producto = await self.producto_repo.obtener_por_id(db, item.producto_id)

            if not producto or not producto.estado_producto:
                raise BadRequestError(
                    f"El producto ID {item.producto_id} no existe o está inactivo."
                )

            # 2. Verificamos que haya suficiente stock
            if producto.stock_producto < item.cantidad:
                raise BadRequestError(
                    f"Stock insuficiente para '{producto.nombre_producto}'. "
                    f"Solicitó {item.cantidad}, pero solo quedan {producto.stock_producto}."
                )

            # 3. Descontamos el stock lógicamente
            producto.stock_producto -= item.cantidad

            # 4. Calculamos el subtotal de esta línea y lo sumamos al gran total
            subtotal = float(producto.precio_producto) * item.cantidad
            total_venta += subtotal

            # 5. Preparamos el modelo del Detalle de Venta
            nuevo_detalle = DetalleVentaModel(
                producto_id=producto.producto_id,
                cantidad=item.cantidad,
                precio_unitario=producto.precio_producto,
            )
            detalles_modelos.append(nuevo_detalle)

        nueva_venta = VentaModel(
            usuario_id=schema.id_usuario,
            monto_total=total_venta,
            detalles=detalles_modelos,
        )
        db.add(nueva_venta)
        await db.commit()
        await db.refresh(nueva_venta)

        return nueva_venta

    async def obtener_venta_por_id(self, db: AsyncSession, venta_id: int) -> VentaModel:
        venta = await self.venta_repo.obtener_por_id(db, venta_id)
        if not venta:
            raise NotFoundError("Venta")
        return venta

    async def obtener_historial_usuario(
        self, db: AsyncSession, usuario_id: int
    ) -> list[VentaModel]:
        ventas = await self.venta_repo.obtener_ventas_por_usuario(db, usuario_id)
        if not ventas:
            raise NotFoundError("Ventas para este usuario")
        return ventas

    async def anular_venta(self, db: AsyncSession, venta_id: int) -> VentaModel:
        venta = await self.venta_repo.obtener_por_id(db, venta_id)
        if not venta:
            raise NotFoundError("Venta")
        if not venta.estado_venta:
            raise BadRequestError("Venta ya anulada")
        for detalle in venta.detalle_ventas:
            producto = await self.producto_repo.obtener_por_id(db, detalle.producto_id)
            if producto:
                producto.stock_producto += detalle.cantidad

        return await self.venta_repo.desactivar_venta(db, venta_id)
