from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.errores import BadRequestError, NotFoundError
from backend.enums import TipoMovimiento, TipoRol
from backend.models.movimiento_inventario_model import MovimientoInventarioModel
from backend.models.producto_tienda_model import ProductoTiendaModel
from backend.models.usuario_model import UsuarioModel
from backend.repositories.producto_tienda_repo import ProductoTiendaRepo
from backend.schemas.producto_tienda_schema import (
    AlertaStockSalida,
    ProductoTiendaActualizar,
    ProductoTiendaInicial,
    ReponerStockSchema,
)
from backend.services.notificacion_service import NotificacionService


class ProductoTiendaService:
    def __init__(self):
        self.repo = ProductoTiendaRepo()
        self.notificacion_service = NotificacionService()

    async def crear_producto(
        self,
        db: AsyncSession,
        schema: ProductoTiendaInicial,
        actor: UsuarioModel,
    ) -> ProductoTiendaModel:
        if schema.precio_producto <= 0:
            raise BadRequestError("El precio del producto debe ser mayor a cero.")
        if schema.stock_producto < 0:
            raise BadRequestError(
                "El stock del producto debe ser un valor no negativo."
            )

        db_producto = ProductoTiendaModel(**schema.model_dump())
        db.add(db_producto)
        await db.flush()

        if db_producto.stock_producto > 0:
            db.add(
                MovimientoInventarioModel(
                    producto_id=db_producto.producto_id,
                    usuario_id=actor.id_usuario,
                    tipo_movimiento=TipoMovimiento.ENTRADA,
                    cantidad=db_producto.stock_producto,
                    motivo="Stock inicial del producto",
                )
            )

        await self.notificacion_service.notificar_finanzas_stock(
            db, db_producto, commit=False
        )
        await db.commit()
        await db.refresh(db_producto)
        return db_producto

    async def obtener_producto_por_id(
        self, db: AsyncSession, producto_id: int, actor: UsuarioModel
    ) -> ProductoTiendaModel:
        producto = await self.repo.obtener_por_id(db, producto_id)
        if not producto:
            raise NotFoundError("Producto")
        if (
            actor.role_id not in (TipoRol.FINANZAS, TipoRol.ADMIN)
            and not producto.estado_producto
        ):
            raise NotFoundError("Producto")
        return producto

    async def obtener_todos_los_productos(
        self, db: AsyncSession
    ) -> list[ProductoTiendaModel]:
        return await self.repo.obtener_todos(db)

    async def obtener_productos_disponibles(
        self, db: AsyncSession
    ) -> list[ProductoTiendaModel]:
        return await self.repo.obtener_productos_disponibles(db)

    async def actualizar_producto(
        self,
        db: AsyncSession,
        producto_id: int,
        schema: ProductoTiendaActualizar,
        actor: UsuarioModel,
    ) -> ProductoTiendaModel:
        producto = await self.repo.obtener_por_id_con_bloqueo(db, producto_id)
        if not producto:
            raise NotFoundError("Producto")

        datos = schema.model_dump(exclude_unset=True, exclude_none=True)
        if not datos:
            return producto

        stock_anterior = producto.stock_producto
        for llave, valor in datos.items():
            setattr(producto, llave, valor)

        diferencia = producto.stock_producto - stock_anterior
        if diferencia != 0:
            db.add(
                MovimientoInventarioModel(
                    producto_id=producto.producto_id,
                    usuario_id=actor.id_usuario,
                    tipo_movimiento=(
                        TipoMovimiento.ENTRADA
                        if diferencia > 0
                        else TipoMovimiento.SALIDA
                    ),
                    cantidad=abs(diferencia),
                    motivo="Ajuste manual de inventario",
                )
            )

        if producto.estado_producto:
            await self.notificacion_service.notificar_finanzas_stock(
                db, producto, commit=False
            )

        await db.commit()
        await db.refresh(producto)
        return producto

    async def reponer_stock(
        self,
        db: AsyncSession,
        producto_id: int,
        schema: ReponerStockSchema,
        actor: UsuarioModel,
    ) -> ProductoTiendaModel:
        producto = await self.repo.obtener_por_id_con_bloqueo(db, producto_id)
        if not producto:
            raise NotFoundError("Producto")

        producto.stock_producto += schema.cantidad
        db.add(
            MovimientoInventarioModel(
                producto_id=producto.producto_id,
                usuario_id=actor.id_usuario,
                tipo_movimiento=TipoMovimiento.ENTRADA,
                cantidad=schema.cantidad,
                motivo=schema.motivo,
            )
        )
        await db.commit()
        await db.refresh(producto)
        return producto

    async def obtener_alertas_stock(
        self, db: AsyncSession
    ) -> list[AlertaStockSalida]:
        productos = await self.repo.obtener_productos_alerta_stock(db)
        return [
            AlertaStockSalida(
                producto_id=p.producto_id,
                nombre_producto=p.nombre_producto,
                stock_producto=p.stock_producto,
                stock_minimo=p.stock_minimo,
                nivel_alerta="agotado" if p.stock_producto == 0 else "stock_bajo",
            )
            for p in productos
        ]

    async def desactivar_producto(
        self, db: AsyncSession, producto_id: int
    ) -> ProductoTiendaModel:
        producto = await self.repo.obtener_por_id(db, producto_id)
        if not producto:
            raise NotFoundError("Producto")
        desactivado = await self.repo.desactivar_producto(db, producto_id)
        if not desactivado:
            raise NotFoundError("Producto")
        return desactivado

    async def activar_producto(
        self, db: AsyncSession, producto_id: int
    ) -> ProductoTiendaModel:
        producto = await self.repo.obtener_por_id(db, producto_id)
        if not producto:
            raise NotFoundError("Producto")
        activado = await self.repo.activar_producto(db, producto_id)
        if not activado:
            raise NotFoundError("Producto")
        return activado
