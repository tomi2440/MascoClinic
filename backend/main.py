from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.database import Base, engine, settings
from backend.models.cita_model import CitaModel  # noqa: F401
from backend.models.detalle_venta_model import DetalleVentaModel  # noqa: F401
from backend.models.mascota_model import MascotaModel  # noqa: F401
from backend.models.movimiento_inventario_model import (  # noqa: F401
    MovimientoInventarioModel,
)
from backend.models.notificacion_model import NotificacionModel  # noqa: F401
from backend.models.producto_tienda_model import ProductoTiendaModel  # noqa: F401
from backend.models.registro_medico_model import RegistroMedicoModel  # noqa: F401
from backend.models.usuario_model import UsuarioModel  # noqa: F401
from backend.models.venta_model import VentaModel  # noqa: F401
from backend.routers import (
    auth_router,
    cita_router,
    mascota_router,
    notificacion_router,
    producto_tienda_router,
    registro_medico_router,
    usuario_router,
    venta_router,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    try:
        yield
    finally:
        await engine.dispose()


app = FastAPI(title="Mascoclinic API", version="1.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router.router)
app.include_router(usuario_router.router)
app.include_router(mascota_router.router)
app.include_router(cita_router.router)
app.include_router(registro_medico_router.router)
app.include_router(producto_tienda_router.router)
app.include_router(venta_router.router)
app.include_router(notificacion_router.router)


@app.get("/")
async def root():
    return {
        "message": "¡Bienvenido al backend de Mascoclinic! Todo marcha sobre ruedas."
    }
