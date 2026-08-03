from fastapi import FastAPI
from contextlib import asynccontextmanager
from backend.database import engine, Base
from backend.models.usuario_model import UsuarioModel
from backend.models.mascota_model import MascotaModel
from backend.models.cita_model import CitaModel
from backend.models.producto_tienda_model import ProductoTiendaModel
from backend.models.venta_model import VentaModel
from backend.models.detalle_venta_model import DetalleVentaModel
from backend.models.registro_medico_model import RegistroMedicoModel
from backend.models.rol_model import RoleModel
from backend.routers import (
    usuario_router,
    mascota_router,
    cita_router,
    producto_tienda_router,
    venta_router,
    registro_medico_router
)
@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Iniciando aplicación")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    print("Aplicación cerrada")

app = FastAPI(title="Mascoclinic API", version="1.0", lifespan=lifespan)

# Registra cada router en la aplicación
app.include_router(usuario_router.router)
app.include_router(mascota_router.router)
app.include_router(cita_router.router)
app.include_router(producto_tienda_router.router)
app.include_router(venta_router.router)
app.include_router(registro_medico_router.router)

@app.get("/")
async def root():
    return {"message": "¡Bienvenido al backend de Mascoclinic! Todo marcha sobre ruedas."}