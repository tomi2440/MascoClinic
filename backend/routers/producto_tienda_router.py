from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.seguridad import get_current_user, requerir_roles
from backend.database import get_db
from backend.enums import TipoRol
from backend.models.usuario_model import UsuarioModel
from backend.schemas.producto_tienda_schema import (
    AlertaStockSalida,
    ProductoTiendaActualizar,
    ProductoTiendaInicial,
    ProductoTiendaSalida,
    ReponerStockSchema,
)
from backend.services.producto_tienda_service import ProductoTiendaService

router = APIRouter(prefix="/productos", tags=["Productos"])
service = ProductoTiendaService()


@router.post(
    "/",
    response_model=ProductoTiendaSalida,
    status_code=status.HTTP_201_CREATED,
)
async def agregar_producto(
    schema: ProductoTiendaInicial,
    db: AsyncSession = Depends(get_db),
    current_user: UsuarioModel = Depends(
        requerir_roles(TipoRol.FINANZAS, TipoRol.ADMIN)
    ),
):
    """
    Registra un nuevo producto en el inventario (Finanzas o Admin).
    """
    return await service.crear_producto(db, schema, current_user)


@router.get("/", response_model=list[ProductoTiendaSalida])
async def listar_productos(
    db: AsyncSession = Depends(get_db),
    _: UsuarioModel = Depends(requerir_roles(TipoRol.FINANZAS, TipoRol.ADMIN)),
):
    """
    Lista todos los productos del inventario, activos e inactivos (Finanzas o Admin).
    """
    return await service.obtener_todos_los_productos(db)


@router.get("/activos", response_model=list[ProductoTiendaSalida])
async def listar_productos_activos(
    db: AsyncSession = Depends(get_db),
    _: UsuarioModel = Depends(get_current_user),
):
    """
    Lista todos los productos activos disponibles en tienda.
    """
    return await service.obtener_productos_disponibles(db)


@router.get("/alertas/stock", response_model=list[AlertaStockSalida])
async def listar_alertas_stock(
    db: AsyncSession = Depends(get_db),
    _: UsuarioModel = Depends(requerir_roles(TipoRol.FINANZAS, TipoRol.ADMIN)),
):
    """
    Muestra los productos con stock bajo o agotados (solo Finanzas y Admin).
    """
    return await service.obtener_alertas_stock(db)


@router.get("/{producto_id}", response_model=ProductoTiendaSalida)
async def mostrar_producto_por_id(
    producto_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UsuarioModel = Depends(get_current_user),
):
    """
    Muestra un producto por su ID.
    """
    return await service.obtener_producto_por_id(db, producto_id, current_user)


@router.patch("/{producto_id}", response_model=ProductoTiendaSalida)
async def actualizar_producto(
    producto_id: int,
    schema: ProductoTiendaActualizar,
    db: AsyncSession = Depends(get_db),
    current_user: UsuarioModel = Depends(
        requerir_roles(TipoRol.FINANZAS, TipoRol.ADMIN)
    ),
):
    """
    Actualiza de forma parcial los datos de un producto (Finanzas o Admin).
    """
    return await service.actualizar_producto(db, producto_id, schema, current_user)


@router.post("/{producto_id}/reponer", response_model=ProductoTiendaSalida)
async def reponer_stock(
    producto_id: int,
    schema: ReponerStockSchema,
    db: AsyncSession = Depends(get_db),
    current_user: UsuarioModel = Depends(
        requerir_roles(TipoRol.FINANZAS, TipoRol.ADMIN)
    ),
):
    """
    Registra una entrada de stock para un producto (Finanzas o Admin).
    """
    return await service.reponer_stock(db, producto_id, schema, current_user)


@router.patch("/{producto_id}/desactivar", response_model=ProductoTiendaSalida)
async def desactivar_producto(
    producto_id: int,
    db: AsyncSession = Depends(get_db),
    _: UsuarioModel = Depends(requerir_roles(TipoRol.FINANZAS, TipoRol.ADMIN)),
):
    """
    Realiza un borrado lógico desactivando a un producto.
    """
    return await service.desactivar_producto(db, producto_id)


@router.patch("/{producto_id}/activar", response_model=ProductoTiendaSalida)
async def activar_producto(
    producto_id: int,
    db: AsyncSession = Depends(get_db),
    _: UsuarioModel = Depends(requerir_roles(TipoRol.FINANZAS, TipoRol.ADMIN)),
):
    """
    Vuelve a activar un producto desactivado.
    """
    return await service.activar_producto(db, producto_id)
