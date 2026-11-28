from datetime import datetime, timedelta, timezone
from decimal import Decimal
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from backend.core.seguridad import obtener_password_hash
from backend.database import Base, get_db
from backend.enums import TipoRol
from backend.main import app
from backend.models.usuario_model import UsuarioModel


@pytest_asyncio.fixture
async def db_session():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(
        bind=engine, expire_on_commit=False, class_=AsyncSession
    )

    async def override_get_db():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db

    async with session_factory() as session:
        # Creamos un admin semilla para pruebas de RBAC
        admin = UsuarioModel(
            username_usuario="admin_seed",
            nombre_usuario="Admin",
            apellido_usuario="Principal",
            telefono_usuario="04120000001",
            email_usuario="admin@mascoclinic.com",
            password_usuario=obtener_password_hash("Admin1234"),
            role_id=TipoRol.ADMIN,
        )
        session.add(admin)
        await session.commit()

    yield

    app.dependency_overrides.clear()
    await engine.dispose()


@pytest_asyncio.fixture
async def client(db_session):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


async def _login(client: AsyncClient, username: str, password: str) -> dict:
    resp = await client.post(
        "/auth/login",
        data={"username": username, "password": password},
    )
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


async def _crear_actores(client: AsyncClient) -> dict:
    admin_headers = await _login(client, "admin_seed", "Admin1234")

    # Registro público de cliente (siempre asigna rol cliente)
    r_cli = await client.post(
        "/auth/registro",
        json={
            "nombre_usuario": "Carlos",
            "apellido_usuario": "Pérez",
            "telefono_usuario": "04141111111",
            "email_usuario": "carlos@test.com",
            "username_usuario": "carlos_cli",
            "password_usuario": "Cliente123",
        },
    )
    assert r_cli.status_code == 201, r_cli.text
    cliente = r_cli.json()
    assert cliente["role_id"] == "cliente"

    # Admin crea veterinario 1, veterinario 2 y finanzas
    r_vet1 = await client.post(
        "/usuarios/",
        headers=admin_headers,
        json={
            "nombre_usuario": "Ana",
            "apellido_usuario": "Vet",
            "telefono_usuario": "04142222222",
            "email_usuario": "ana@test.com",
            "username_usuario": "ana_vet",
            "password_usuario": "VetPass123",
            "role_id": "veterinario",
        },
    )
    assert r_vet1.status_code == 201, r_vet1.text

    r_vet2 = await client.post(
        "/usuarios/",
        headers=admin_headers,
        json={
            "nombre_usuario": "Luis",
            "apellido_usuario": "Vet",
            "telefono_usuario": "04143333333",
            "email_usuario": "luis@test.com",
            "username_usuario": "luis_vet",
            "password_usuario": "VetPass123",
            "role_id": "veterinario",
        },
    )
    assert r_vet2.status_code == 201, r_vet2.text

    r_fin = await client.post(
        "/usuarios/",
        headers=admin_headers,
        json={
            "nombre_usuario": "Sofía",
            "apellido_usuario": "Finanzas",
            "telefono_usuario": "04144444444",
            "email_usuario": "sofia@test.com",
            "username_usuario": "sofia_fin",
            "password_usuario": "FinPass123",
            "role_id": "finanzas",
        },
    )
    assert r_fin.status_code == 201, r_fin.text

    return {
        "admin_headers": admin_headers,
        "cliente": cliente,
        "cliente_headers": await _login(client, "carlos_cli", "Cliente123"),
        "vet1": r_vet1.json(),
        "vet1_headers": await _login(client, "ana_vet", "VetPass123"),
        "vet2": r_vet2.json(),
        "vet2_headers": await _login(client, "luis_vet", "VetPass123"),
        "finanzas": r_fin.json(),
        "finanzas_headers": await _login(client, "sofia_fin", "FinPass123"),
    }


@pytest.mark.asyncio
async def test_auth_rbac_y_actualizacion_usuario(client: AsyncClient):
    actores = await _crear_actores(client)

    # Sin token -> 401
    r_sin_token = await client.get("/auth/me")
    assert r_sin_token.status_code == 401

    # Cliente no puede crear usuarios con rol admin -> 403
    r_forbid = await client.post(
        "/usuarios/",
        headers=actores["cliente_headers"],
        json={
            "nombre_usuario": "Hacker",
            "apellido_usuario": "Test",
            "telefono_usuario": "04149999999",
            "email_usuario": "hacker@test.com",
            "username_usuario": "hacker01",
            "password_usuario": "Hack1234",
            "role_id": "admin",
        },
    )
    assert r_forbid.status_code == 403

    # Actualizar email propio (verifica fix de gmail_usuario -> email_usuario)
    cli_id = actores["cliente"]["id_usuario"]
    r_upd = await client.patch(
        f"/usuarios/{cli_id}",
        headers=actores["cliente_headers"],
        json={"email_usuario": "carlos.nuevo@test.com"},
    )
    assert r_upd.status_code == 200, r_upd.text
    assert r_upd.json()["email_usuario"] == "carlos.nuevo@test.com"

    # Duplicado al actualizar -> 409 Conflict (no 500)
    r_dup = await client.patch(
        f"/usuarios/{cli_id}",
        headers=actores["cliente_headers"],
        json={"email_usuario": "ana@test.com"},
    )
    assert r_dup.status_code == 409


@pytest.mark.asyncio
async def test_flujo_completo_mascotas_citas_reprogramacion_y_historial(
    client: AsyncClient,
):
    actores = await _crear_actores(client)
    cli_headers = actores["cliente_headers"]
    vet1_headers = actores["vet1_headers"]
    vet1_id = actores["vet1"]["id_usuario"]
    vet2_id = actores["vet2"]["id_usuario"]

    # Crear 2 mascotas para el cliente
    r_m1 = await client.post(
        "/mascotas/",
        headers=cli_headers,
        json={
            "nombre_mascota": "Max",
            "especie_mascota": "Perro",
            "raza_mascota": "Labrador",
            "edad_mascota": 3,
        },
    )
    assert r_m1.status_code == 201, r_m1.text
    mascota1 = r_m1.json()

    r_m2 = await client.post(
        "/mascotas/",
        headers=cli_headers,
        json={
            "nombre_mascota": "Luna",
            "especie_mascota": "Gato",
            "raza_mascota": "Siamés",
            "edad_mascota": 2,
        },
    )
    assert r_m2.status_code == 201, r_m2.text
    mascota2 = r_m2.json()

    # Fecha futura fija a las 10:00 UTC (dentro de 2 días)
    fecha_base = (datetime.now(timezone.utc) + timedelta(days=2)).replace(
        hour=10, minute=0, second=0, microsecond=0
    )

    # No permite asignar a un usuario que no es veterinario
    r_bad_vet = await client.post(
        "/citas/",
        headers=cli_headers,
        json={
            "fecha_hora_cita": fecha_base.isoformat(),
            "id_mascota": mascota1["id_mascota"],
            "id_veterinario": actores["finanzas"]["id_usuario"],
            "motivo_cita": "Vacunación",
        },
    )
    assert r_bad_vet.status_code == 400

    # Crear cita válida
    r_c1 = await client.post(
        "/citas/",
        headers=cli_headers,
        json={
            "fecha_hora_cita": fecha_base.isoformat(),
            "id_mascota": mascota1["id_mascota"],
            "id_veterinario": vet1_id,
            "motivo_cita": "Control anual",
        },
    )
    assert r_c1.status_code == 201, r_c1.text
    cita1 = r_c1.json()
    assert cita1["motivo_cita"] == "Control anual"
    assert cita1["estado_cita"] == "pendiente"

    # RF04: mismo cliente NO puede reservar con otro veterinario en el mismo bloque (10:15)
    r_overlap_cli = await client.post(
        "/citas/",
        headers=cli_headers,
        json={
            "fecha_hora_cita": (fecha_base + timedelta(minutes=15)).isoformat(),
            "id_mascota": mascota2["id_mascota"],
            "id_veterinario": vet2_id,
            "motivo_cita": "Desparasitación",
        },
    )
    assert r_overlap_cli.status_code == 409

    # Consultar citas por día (verifica fix de date en cita_router + cita_repo)
    dia_str = fecha_base.date().isoformat()
    r_dia = await client.get(f"/citas/dia/{dia_str}", headers=vet1_headers)
    assert r_dia.status_code == 200, r_dia.text
    assert len(r_dia.json()) == 1

    # Consultar disponibilidad del veterinario
    r_disp = await client.get(
        f"/citas/disponibilidad?veterinario_id={vet1_id}&fecha={dia_str}",
        headers=cli_headers,
    )
    assert r_disp.status_code == 200, r_disp.text
    assert "10:00" in r_disp.json()["horarios_ocupados"]
    assert "10:30" in r_disp.json()["horarios_disponibles"]

    # Veterinario cancela con motivo y propone nueva fecha (+2 horas)
    nueva_fecha = fecha_base + timedelta(hours=2)
    r_cancel = await client.patch(
        f"/citas/{cita1['id_cita']}/cancelar",
        headers=vet1_headers,
        json={
            "motivo_cancelacion": "Cirugía de emergencia",
            "fecha_propuesta": nueva_fecha.isoformat(),
        },
    )
    assert r_cancel.status_code == 200, r_cancel.text
    assert r_cancel.json()["estado_cita"] == "cancelada"
    assert r_cancel.json()["motivo_cancelacion"] == "Cirugía de emergencia"
    assert r_cancel.json()["fecha_propuesta"] is not None

    # Veterinario no puede aceptar su propia propuesta -> 403
    r_self_acc = await client.patch(
        f"/citas/{cita1['id_cita']}/aceptar-reprogramacion",
        headers=vet1_headers,
    )
    assert r_self_acc.status_code == 403

    # Cliente acepta la reprogramación -> cita queda confirmada en la nueva fecha
    r_acc = await client.patch(
        f"/citas/{cita1['id_cita']}/aceptar-reprogramacion",
        headers=cli_headers,
    )
    assert r_acc.status_code == 200, r_acc.text
    assert r_acc.json()["estado_cita"] == "confirmada"
    assert r_acc.json()["fecha_propuesta"] is None

    # RF03: Veterinario crea registro médico y biométrico -> cita pasa a completada
    r_reg = await client.post(
        "/registros/",
        headers=vet1_headers,
        json={
            "id_cita": cita1["id_cita"],
            "peso_mascota": 24.5,
            "temperatura_mascota": 38.5,
            "frecuencia_cardiaca": 90,
            "sintomas_mascota": "Ninguno",
            "diagnostico_mascota": "Paciente sano",
            "tratamiento_mascota": "Vacuna polivalente",
        },
    )
    assert r_reg.status_code == 201, r_reg.text

    # Verificar historial médico por mascota
    r_hist = await client.get(
        f"/registros/mascota/{mascota1['id_mascota']}",
        headers=vet1_headers,
    )
    assert r_hist.status_code == 200, r_hist.text
    assert len(r_hist.json()) == 1
    assert r_hist.json()[0]["peso_mascota"] == 24.5

    # Notificaciones generadas para el cliente
    r_notifs = await client.get("/notificaciones/", headers=cli_headers)
    assert r_notifs.status_code == 200
    assert len(r_notifs.json()) >= 1


@pytest.mark.asyncio
async def test_productos_ventas_alertas_stock_anulacion_y_finanzas(
    client: AsyncClient,
):
    actores = await _crear_actores(client)
    cli_headers = actores["cliente_headers"]
    fin_headers = actores["finanzas_headers"]

    # Listado vacío devuelve 200 [] (no 404)
    r_vacio = await client.get("/productos/", headers=fin_headers)
    assert r_vacio.status_code == 200
    assert r_vacio.json() == []

    # Cliente no puede crear productos -> 403
    r_forbid = await client.post(
        "/productos/",
        headers=cli_headers,
        json={
            "nombre_producto": "Collar",
            "descripcion_producto": "Collar antipulgas",
            "precio_producto": "15.50",
            "stock_producto": 10,
            "stock_minimo": 3,
        },
    )
    assert r_forbid.status_code == 403

    # Finanzas crea producto con stock 5 y stock_minimo 3
    r_prod = await client.post(
        "/productos/",
        headers=fin_headers,
        json={
            "nombre_producto": "Antiparasitario",
            "descripcion_producto": "Tableta masticable",
            "precio_producto": "12.50",
            "stock_producto": 5,
            "stock_minimo": 3,
        },
    )
    assert r_prod.status_code == 201, r_prod.text
    prod = r_prod.json()
    assert prod["producto_id"] == 1

    # Cliente compra 3 unidades (queda stock 2 <= stock_minimo 3 -> genera alerta a Finanzas)
    r_venta = await client.post(
        "/ventas/",
        headers=cli_headers,
        json={"detalles": [{"producto_id": prod["producto_id"], "cantidad": 3}]},
    )
    assert r_venta.status_code == 201, r_venta.text
    venta = r_venta.json()
    assert Decimal(str(venta["total_venta"])) == Decimal("37.50")
    assert len(venta["detalle_ventas"]) == 1
    assert venta["detalle_ventas"][0]["detalle_id"] >= 1

    # Alertas de stock bajo para Finanzas
    r_alertas = await client.get("/productos/alertas/stock", headers=fin_headers)
    assert r_alertas.status_code == 200
    assert len(r_alertas.json()) == 1
    assert r_alertas.json()[0]["nivel_alerta"] == "stock_bajo"

    # Notificación automática recibida por el usuario de Finanzas
    r_notif_fin = await client.get("/notificaciones/", headers=fin_headers)
    assert r_notif_fin.status_code == 200
    assert any(n["tipo"] == "stock_bajo" for n in r_notif_fin.json())

    # Anular la venta restaura stock sin MissingGreenlet
    r_anular = await client.patch(
        f"/ventas/{venta['venta_id']}/anular", headers=fin_headers
    )
    assert r_anular.status_code == 200, r_anular.text
    assert r_anular.json()["estado_venta"] is False

    # Confirmar stock restaurado a 5
    r_prod_post = await client.get(
        f"/productos/{prod['producto_id']}", headers=fin_headers
    )
    assert r_prod_post.json()["stock_producto"] == 5

    # Reponer stock (+10 -> stock 15)
    r_rep = await client.post(
        f"/productos/{prod['producto_id']}/reponer",
        headers=fin_headers,
        json={"cantidad": 10, "motivo": "Pedido a proveedor"},
    )
    assert r_rep.status_code == 200, r_rep.text
    assert r_rep.json()["stock_producto"] == 15

    # Resumen financiero y movimientos de inventario (RF05)
    r_resumen = await client.get("/ventas/finanzas/resumen", headers=fin_headers)
    assert r_resumen.status_code == 200, r_resumen.text
    resumen = r_resumen.json()
    assert resumen["total_ventas_anuladas"] == 1
    assert resumen["total_entradas_stock"] == 18  # 5 inicial + 3 anulación + 10 reposición
    assert resumen["total_salidas_stock"] == 3

    r_movs = await client.get("/ventas/finanzas/movimientos", headers=fin_headers)
    assert r_movs.status_code == 200
    assert len(r_movs.json()) == 4
