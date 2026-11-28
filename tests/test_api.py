from datetime import datetime, timedelta, timezone
from decimal import Decimal
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from backend.core.seguridad import obtener_password_hash, verificar_password
from backend.database import Base, Settings, get_db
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

    yield session_factory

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

    # Cliente acepta la reprogramación -> cita queda confirmada en la nueva fecha y limpia motivo_cancelacion
    r_acc = await client.patch(
        f"/citas/{cita1['id_cita']}/aceptar-reprogramacion",
        headers=cli_headers,
    )
    assert r_acc.status_code == 200, r_acc.text
    assert r_acc.json()["estado_cita"] == "confirmada"
    assert r_acc.json()["fecha_propuesta"] is None
    assert r_acc.json()["motivo_cancelacion"] is None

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


@pytest.mark.asyncio
async def test_anti_idor_entre_clientes(client: AsyncClient):
    actores = await _crear_actores(client)
    cli1 = actores["cliente"]
    cli1_headers = actores["cliente_headers"]
    vet1_id = actores["vet1"]["id_usuario"]
    vet1_headers = actores["vet1_headers"]
    fin_headers = actores["finanzas_headers"]

    # Registrar un segundo cliente
    r_cli2 = await client.post(
        "/auth/registro",
        json={
            "nombre_usuario": "Elena",
            "apellido_usuario": "Gómez",
            "telefono_usuario": "04145555555",
            "email_usuario": "elena@test.com",
            "username_usuario": "elena_cli",
            "password_usuario": "Cliente123",
        },
    )
    assert r_cli2.status_code == 201, r_cli2.text
    cli2_headers = await _login(client, "elena_cli", "Cliente123")

    # Cliente 1 crea mascota, cita, registro médico (via vet1) y venta
    r_m = await client.post(
        "/mascotas/",
        headers=cli1_headers,
        json={
            "nombre_mascota": "Rocky",
            "especie_mascota": "Perro",
            "raza_mascota": "Boxer",
            "edad_mascota": 4,
        },
    )
    assert r_m.status_code == 201, r_m.text
    mascota_id = r_m.json()["id_mascota"]

    fecha_cita = (datetime.now(timezone.utc) + timedelta(days=3)).replace(
        hour=11, minute=0, second=0, microsecond=0
    )
    r_c = await client.post(
        "/citas/",
        headers=cli1_headers,
        json={
            "fecha_hora_cita": fecha_cita.isoformat(),
            "id_mascota": mascota_id,
            "id_veterinario": vet1_id,
            "motivo_cita": "Revisión general",
        },
    )
    assert r_c.status_code == 201, r_c.text
    cita_id = r_c.json()["id_cita"]

    # Confirmar cita (genera notificación para cliente 1) y registrar historial médico
    r_conf = await client.patch(
        f"/citas/{cita_id}/confirmar", headers=vet1_headers
    )
    assert r_conf.status_code == 200, r_conf.text

    r_reg = await client.post(
        "/registros/",
        headers=vet1_headers,
        json={
            "id_cita": cita_id,
            "peso_mascota": 18.0,
            "temperatura_mascota": 38.4,
            "frecuencia_cardiaca": 88,
            "sintomas_mascota": "Ninguno",
            "diagnostico_mascota": "Sano",
            "tratamiento_mascota": "Ninguno",
        },
    )
    assert r_reg.status_code == 201, r_reg.text

    # Crear producto y venta para cliente 1
    r_prod = await client.post(
        "/productos/",
        headers=fin_headers,
        json={
            "nombre_producto": "Shampoo",
            "descripcion_producto": "Shampoo hipoalergénico",
            "precio_producto": "10.00",
            "stock_producto": 10,
            "stock_minimo": 2,
        },
    )
    assert r_prod.status_code == 201, r_prod.text
    prod_id = r_prod.json()["producto_id"]

    r_venta = await client.post(
        "/ventas/",
        headers=cli1_headers,
        json={"detalles": [{"producto_id": prod_id, "cantidad": 1}]},
    )
    assert r_venta.status_code == 201, r_venta.text
    venta_id = r_venta.json()["venta_id"]

    # Obtener una notificación de cliente 1
    r_notifs_cli1 = await client.get("/notificaciones/", headers=cli1_headers)
    assert r_notifs_cli1.status_code == 200
    assert len(r_notifs_cli1.json()) >= 1
    notif_cli1_id = r_notifs_cli1.json()[0]["id_notificacion"]

    # Anti-IDOR: Mascotas
    assert (
        await client.get(f"/mascotas/{mascota_id}", headers=cli2_headers)
    ).status_code == 403
    assert (
        await client.get(
            f"/mascotas/?usuario_id={cli1['id_usuario']}", headers=cli2_headers
        )
    ).status_code == 403
    assert (
        await client.patch(
            f"/mascotas/{mascota_id}",
            headers=cli2_headers,
            json={"nombre_mascota": "Hack"},
        )
    ).status_code == 403

    # Anti-IDOR: Citas
    assert (
        await client.get(
            f"/citas/usuario/{cli1['id_usuario']}", headers=cli2_headers
        )
    ).status_code == 403
    assert (
        await client.patch(
            f"/citas/{cita_id}",
            headers=cli2_headers,
            json={"motivo_cita": "Alterado"},
        )
    ).status_code == 403
    assert (
        await client.patch(
            f"/citas/{cita_id}/cancelar",
            headers=cli2_headers,
            json={"motivo_cancelacion": "Intento externo"},
        )
    ).status_code == 403

    # Anti-IDOR: Ventas
    assert (
        await client.get(f"/ventas/{venta_id}", headers=cli2_headers)
    ).status_code == 403
    assert (
        await client.get(
            f"/ventas/usuario/{cli1['id_usuario']}", headers=cli2_headers
        )
    ).status_code == 403

    # Anti-IDOR: Historial médico
    assert (
        await client.get(f"/registros/cita/{cita_id}", headers=cli2_headers)
    ).status_code == 403
    assert (
        await client.get(
            f"/registros/mascota/{mascota_id}", headers=cli2_headers
        )
    ).status_code == 403

    # Anti-IDOR: Notificaciones
    assert (
        await client.patch(
            f"/notificaciones/{notif_cli1_id}/leer", headers=cli2_headers
        )
    ).status_code == 403
    r_notifs_cli2 = await client.get("/notificaciones/", headers=cli2_headers)
    assert r_notifs_cli2.status_code == 200
    assert all(
        n["id_notificacion"] != notif_cli1_id for n in r_notifs_cli2.json()
    )


@pytest.mark.asyncio
async def test_aislamiento_veterinarios_citas_dia_y_listado_publico(
    client: AsyncClient,
):
    actores = await _crear_actores(client)
    cli_headers = actores["cliente_headers"]
    vet1_id = actores["vet1"]["id_usuario"]
    vet2_id = actores["vet2"]["id_usuario"]
    vet1_headers = actores["vet1_headers"]
    vet2_headers = actores["vet2_headers"]
    admin_headers = actores["admin_headers"]

    # GET /usuarios/veterinarios no expone email, telefono ni username
    r_vets = await client.get("/usuarios/veterinarios", headers=cli_headers)
    assert r_vets.status_code == 200, r_vets.text
    vets = r_vets.json()
    assert len(vets) == 2
    for v in vets:
        assert set(v.keys()) == {
            "id_usuario",
            "nombre_usuario",
            "apellido_usuario",
            "role_id",
        }
        assert "email_usuario" not in v
        assert "telefono_usuario" not in v
        assert "username_usuario" not in v

    # Crear mascota y 2 citas en el mismo día con veterinarios distintos
    r_m = await client.post(
        "/mascotas/",
        headers=cli_headers,
        json={
            "nombre_mascota": "Toby",
            "especie_mascota": "Perro",
            "raza_mascota": "Beagle",
            "edad_mascota": 2,
        },
    )
    mascota_id = r_m.json()["id_mascota"]

    fecha1 = (datetime.now(timezone.utc) + timedelta(days=4)).replace(
        hour=9, minute=0, second=0, microsecond=0
    )
    fecha2 = fecha1 + timedelta(hours=2)

    r_c1 = await client.post(
        "/citas/",
        headers=cli_headers,
        json={
            "fecha_hora_cita": fecha1.isoformat(),
            "id_mascota": mascota_id,
            "id_veterinario": vet1_id,
            "motivo_cita": "Cita Vet 1",
        },
    )
    assert r_c1.status_code == 201, r_c1.text

    r_c2 = await client.post(
        "/citas/",
        headers=cli_headers,
        json={
            "fecha_hora_cita": fecha2.isoformat(),
            "id_mascota": mascota_id,
            "id_veterinario": vet2_id,
            "motivo_cita": "Cita Vet 2",
        },
    )
    assert r_c2.status_code == 201, r_c2.text

    dia_str = fecha1.date().isoformat()
    r_dia_v1 = await client.get(f"/citas/dia/{dia_str}", headers=vet1_headers)
    assert r_dia_v1.status_code == 200
    assert len(r_dia_v1.json()) == 1
    assert r_dia_v1.json()[0]["id_veterinario"] == vet1_id

    r_dia_v2 = await client.get(f"/citas/dia/{dia_str}", headers=vet2_headers)
    assert r_dia_v2.status_code == 200
    assert len(r_dia_v2.json()) == 1
    assert r_dia_v2.json()[0]["id_veterinario"] == vet2_id

    r_dia_admin = await client.get(
        f"/citas/dia/{dia_str}", headers=admin_headers
    )
    assert r_dia_admin.status_code == 200
    assert len(r_dia_admin.json()) == 2


@pytest.mark.asyncio
async def test_producto_desactivado_visibilidad_por_rol(client: AsyncClient):
    actores = await _crear_actores(client)
    cli_headers = actores["cliente_headers"]
    fin_headers = actores["finanzas_headers"]
    admin_headers = actores["admin_headers"]

    r_prod = await client.post(
        "/productos/",
        headers=fin_headers,
        json={
            "nombre_producto": "Correa",
            "descripcion_producto": "Correa retráctil",
            "precio_producto": "20.00",
            "stock_producto": 8,
            "stock_minimo": 2,
        },
    )
    assert r_prod.status_code == 201
    prod_id = r_prod.json()["producto_id"]

    # Activo -> cliente puede verlo
    assert (
        await client.get(f"/productos/{prod_id}", headers=cli_headers)
    ).status_code == 200

    # Desactivar -> cliente recibe 404, Finanzas y Admin reciben 200
    r_des = await client.patch(
        f"/productos/{prod_id}/desactivar", headers=fin_headers
    )
    assert r_des.status_code == 200
    assert r_des.json()["estado_producto"] is False

    assert (
        await client.get(f"/productos/{prod_id}", headers=cli_headers)
    ).status_code == 404

    r_fin = await client.get(f"/productos/{prod_id}", headers=fin_headers)
    assert r_fin.status_code == 200
    assert r_fin.json()["estado_producto"] is False

    r_adm = await client.get(f"/productos/{prod_id}", headers=admin_headers)
    assert r_adm.status_code == 200
    assert r_adm.json()["estado_producto"] is False


@pytest.mark.asyncio
async def test_patch_con_nulls_explicitos_y_validacion_telefono(
    client: AsyncClient,
):
    actores = await _crear_actores(client)
    cli_id = actores["cliente"]["id_usuario"]
    cli_headers = actores["cliente_headers"]
    vet1_id = actores["vet1"]["id_usuario"]
    vet1_headers = actores["vet1_headers"]
    fin_headers = actores["finanzas_headers"]

    # Teléfono con menos de 10 dígitos -> 422 (no rompe UsuarioSalida con 500)
    r_tel_8 = await client.patch(
        f"/usuarios/{cli_id}",
        headers=cli_headers,
        json={"telefono_usuario": "04141234"},
    )
    assert r_tel_8.status_code == 422

    r_tel_9 = await client.patch(
        f"/usuarios/{cli_id}",
        headers=cli_headers,
        json={"telefono_usuario": "041412345"},
    )
    assert r_tel_9.status_code == 422

    # Teléfono válido de 10 dígitos -> 200
    r_tel_10 = await client.patch(
        f"/usuarios/{cli_id}",
        headers=cli_headers,
        json={"telefono_usuario": "0414123456"},
    )
    assert r_tel_10.status_code == 200, r_tel_10.text
    assert r_tel_10.json()["telefono_usuario"] == "0414123456"

    # PATCH usuario con nulls explícitos -> 200 sin sobrescribir con None
    r_usr_null = await client.patch(
        f"/usuarios/{cli_id}",
        headers=cli_headers,
        json={
            "nombre_usuario": None,
            "apellido_usuario": None,
            "telefono_usuario": None,
            "email_usuario": None,
            "username_usuario": None,
            "estado_usuario": None,
        },
    )
    assert r_usr_null.status_code == 200, r_usr_null.text
    assert r_usr_null.json()["nombre_usuario"] == "Carlos"
    assert r_usr_null.json()["telefono_usuario"] == "0414123456"

    # PATCH mascota con nulls explícitos -> 200
    r_m = await client.post(
        "/mascotas/",
        headers=cli_headers,
        json={
            "nombre_mascota": "Milo",
            "especie_mascota": "Gato",
            "raza_mascota": "Común",
            "edad_mascota": 1,
        },
    )
    mascota_id = r_m.json()["id_mascota"]
    r_m_null = await client.patch(
        f"/mascotas/{mascota_id}",
        headers=cli_headers,
        json={
            "nombre_mascota": None,
            "especie_mascota": None,
            "raza_mascota": None,
            "edad_mascota": None,
            "estado_mascota": None,
        },
    )
    assert r_m_null.status_code == 200, r_m_null.text
    assert r_m_null.json()["nombre_mascota"] == "Milo"
    assert r_m_null.json()["edad_mascota"] == 1

    # PATCH cita con nulls explícitos -> 200 y no borra campos obligatorios
    fecha_cita = (datetime.now(timezone.utc) + timedelta(days=5)).replace(
        hour=14, minute=0, second=0, microsecond=0
    )
    r_c = await client.post(
        "/citas/",
        headers=cli_headers,
        json={
            "fecha_hora_cita": fecha_cita.isoformat(),
            "id_mascota": mascota_id,
            "id_veterinario": vet1_id,
            "motivo_cita": "Vacuna",
        },
    )
    cita_id = r_c.json()["id_cita"]
    r_c_null = await client.patch(
        f"/citas/{cita_id}",
        headers=cli_headers,
        json={
            "fecha_hora_cita": None,
            "id_mascota": None,
            "id_veterinario": None,
            "motivo_cita": None,
        },
    )
    assert r_c_null.status_code == 200, r_c_null.text
    assert r_c_null.json()["id_veterinario"] == vet1_id
    assert r_c_null.json()["id_mascota"] == mascota_id
    assert r_c_null.json()["motivo_cita"] == "Vacuna"

    # PATCH producto con nulls explícitos -> 200 sin TypeError/IntegrityError
    r_p = await client.post(
        "/productos/",
        headers=fin_headers,
        json={
            "nombre_producto": "Alimento",
            "descripcion_producto": "Saco 5kg",
            "precio_producto": "25.00",
            "stock_producto": 12,
            "stock_minimo": 3,
        },
    )
    prod_id = r_p.json()["producto_id"]
    r_p_null = await client.patch(
        f"/productos/{prod_id}",
        headers=fin_headers,
        json={
            "nombre_producto": None,
            "descripcion_producto": None,
            "precio_producto": None,
            "stock_producto": None,
            "stock_minimo": None,
            "estado_producto": None,
        },
    )
    assert r_p_null.status_code == 200, r_p_null.text
    assert r_p_null.json()["nombre_producto"] == "Alimento"
    assert r_p_null.json()["stock_producto"] == 12

    # PATCH registro médico con nulls explícitos -> 200
    assert (
        await client.patch(f"/citas/{cita_id}/confirmar", headers=vet1_headers)
    ).status_code == 200
    r_reg = await client.post(
        "/registros/",
        headers=vet1_headers,
        json={
            "id_cita": cita_id,
            "peso_mascota": 4.2,
            "temperatura_mascota": 38.6,
            "frecuencia_cardiaca": 120,
            "sintomas_mascota": "Estornudos",
            "diagnostico_mascota": "Resfriado leve",
            "tratamiento_mascota": "Reposo",
        },
    )
    reg_id = r_reg.json()["id_registro_medico"]
    r_reg_null = await client.patch(
        f"/registros/{reg_id}",
        headers=vet1_headers,
        json={
            "peso_mascota": None,
            "sintomas_mascota": None,
            "diagnostico_mascota": None,
            "tratamiento_mascota": None,
            "estado_registro_medico": None,
        },
    )
    assert r_reg_null.status_code == 200, r_reg_null.text
    assert r_reg_null.json()["peso_mascota"] == 4.2
    assert r_reg_null.json()["sintomas_mascota"] == "Estornudos"


@pytest.mark.asyncio
async def test_carrito_duplicados_stock_insuficiente_y_doble_anulacion(
    client: AsyncClient,
):
    actores = await _crear_actores(client)
    cli_headers = actores["cliente_headers"]
    fin_headers = actores["finanzas_headers"]

    r_p1 = await client.post(
        "/productos/",
        headers=fin_headers,
        json={
            "nombre_producto": "Juguete",
            "descripcion_producto": "Pelota resistente",
            "precio_producto": "10.00",
            "stock_producto": 10,
            "stock_minimo": 2,
        },
    )
    r_p2 = await client.post(
        "/productos/",
        headers=fin_headers,
        json={
            "nombre_producto": "Snack",
            "descripcion_producto": "Galletas dentales",
            "precio_producto": "5.00",
            "stock_producto": 4,
            "stock_minimo": 1,
        },
    )
    p1_id = r_p1.json()["producto_id"]
    p2_id = r_p2.json()["producto_id"]

    # Carrito con producto p1 repetido (2 + 3 = 5) y p2 (2) -> total = 5*10 + 2*5 = 60.00
    r_venta = await client.post(
        "/ventas/",
        headers=cli_headers,
        json={
            "detalles": [
                {"producto_id": p2_id, "cantidad": 2},
                {"producto_id": p1_id, "cantidad": 2},
                {"producto_id": p1_id, "cantidad": 3},
            ]
        },
    )
    assert r_venta.status_code == 201, r_venta.text
    venta = r_venta.json()
    assert Decimal(str(venta["total_venta"])) == Decimal("60.00")
    assert len(venta["detalle_ventas"]) == 2
    cantidades = {d["producto_id"]: d["cantidad"] for d in venta["detalle_ventas"]}
    assert cantidades == {p1_id: 5, p2_id: 2}
    assert all(d["estado_detalle_venta"] is True for d in venta["detalle_ventas"])

    # Stock insuficiente al intentar comprar 6 unidades de p1 (solo quedan 5) -> 400
    r_insuf = await client.post(
        "/ventas/",
        headers=cli_headers,
        json={"detalles": [{"producto_id": p1_id, "cantidad": 6}]},
    )
    assert r_insuf.status_code == 400

    # Anular venta -> 200, estado_venta=False y todos los detalles estado_detalle_venta=False
    r_anular1 = await client.patch(
        f"/ventas/{venta['venta_id']}/anular", headers=fin_headers
    )
    assert r_anular1.status_code == 200, r_anular1.text
    venta_anulada = r_anular1.json()
    assert venta_anulada["estado_venta"] is False
    assert all(
        d["estado_detalle_venta"] is False
        for d in venta_anulada["detalle_ventas"]
    )

    # Doble anulación -> 400 y el stock no se duplica
    r_anular2 = await client.patch(
        f"/ventas/{venta['venta_id']}/anular", headers=fin_headers
    )
    assert r_anular2.status_code == 400

    r_p1_post = await client.get(f"/productos/{p1_id}", headers=fin_headers)
    r_p2_post = await client.get(f"/productos/{p2_id}", headers=fin_headers)
    assert r_p1_post.json()["stock_producto"] == 10
    assert r_p2_post.json()["stock_producto"] == 4


@pytest.mark.asyncio
async def test_no_aceptar_reprogramacion_en_cita_completada_y_limpieza_propuestas(
    client: AsyncClient,
):
    actores = await _crear_actores(client)
    cli_headers = actores["cliente_headers"]
    vet1_id = actores["vet1"]["id_usuario"]
    vet1_headers = actores["vet1_headers"]

    r_m = await client.post(
        "/mascotas/",
        headers=cli_headers,
        json={
            "nombre_mascota": "Simba",
            "especie_mascota": "Gato",
            "raza_mascota": "Persa",
            "edad_mascota": 3,
        },
    )
    mascota_id = r_m.json()["id_mascota"]

    fecha_base = (datetime.now(timezone.utc) + timedelta(days=3)).replace(
        hour=15, minute=0, second=0, microsecond=0
    )
    r_c = await client.post(
        "/citas/",
        headers=cli_headers,
        json={
            "fecha_hora_cita": fecha_base.isoformat(),
            "id_mascota": mascota_id,
            "id_veterinario": vet1_id,
            "motivo_cita": "Chequeo",
        },
    )
    cita_id = r_c.json()["id_cita"]

    # Proponer reprogramación antes de confirmar; al confirmar debe limpiar fecha_propuesta
    r_prop1 = await client.patch(
        f"/citas/{cita_id}/proponer-reprogramacion",
        headers=cli_headers,
        json={"fecha_propuesta": (fecha_base + timedelta(hours=1)).isoformat()},
    )
    assert r_prop1.status_code == 200
    assert r_prop1.json()["fecha_propuesta"] is not None

    r_conf = await client.patch(
        f"/citas/{cita_id}/confirmar", headers=vet1_headers
    )
    assert r_conf.status_code == 200
    assert r_conf.json()["fecha_propuesta"] is None
    assert r_conf.json()["propuesta_por_id"] is None

    # Proponer reprogramación sobre cita confirmada y luego completarla con registro médico
    r_prop2 = await client.patch(
        f"/citas/{cita_id}/proponer-reprogramacion",
        headers=vet1_headers,
        json={"fecha_propuesta": (fecha_base + timedelta(hours=2)).isoformat()},
    )
    assert r_prop2.status_code == 200
    assert r_prop2.json()["fecha_propuesta"] is not None

    r_reg = await client.post(
        "/registros/",
        headers=vet1_headers,
        json={
            "id_cita": cita_id,
            "peso_mascota": 5.1,
            "sintomas_mascota": "Ninguno",
            "diagnostico_mascota": "Sano",
            "tratamiento_mascota": "Control en 6 meses",
        },
    )
    assert r_reg.status_code == 201, r_reg.text

    # La cita completada debe tener fecha_propuesta y propuesta_por_id limpias
    r_citas_cli = await client.get(
        f"/citas/usuario/{actores['cliente']['id_usuario']}",
        headers=cli_headers,
    )
    cita_post = next(c for c in r_citas_cli.json() if c["id_cita"] == cita_id)
    assert cita_post["estado_cita"] == "completada"
    assert cita_post["fecha_propuesta"] is None
    assert cita_post["propuesta_por_id"] is None

    # No permitir aceptar-reprogramacion sobre cita ya completada -> 409
    r_acc_comp = await client.patch(
        f"/citas/{cita_id}/aceptar-reprogramacion", headers=cli_headers
    )
    assert r_acc_comp.status_code == 409

    # Desactivar registro médico -> no aparece en historial de mascota ni para cliente por cita
    reg_id = r_reg.json()["id_registro_medico"]
    r_des = await client.patch(
        f"/registros/{reg_id}",
        headers=vet1_headers,
        json={"estado_registro_medico": False},
    )
    assert r_des.status_code == 200

    r_hist = await client.get(
        f"/registros/mascota/{mascota_id}", headers=cli_headers
    )
    assert r_hist.status_code == 200
    assert r_hist.json() == []

    r_por_cita_cli = await client.get(
        f"/registros/cita/{cita_id}", headers=cli_headers
    )
    assert r_por_cita_cli.status_code == 404


@pytest.mark.asyncio
async def test_recordatorio_automatico_cita_proxima_y_disponibilidad_pasada(
    client: AsyncClient,
):
    actores = await _crear_actores(client)
    cli_headers = actores["cliente_headers"]
    vet1_id = actores["vet1"]["id_usuario"]
    vet1_headers = actores["vet1_headers"]

    r_m = await client.post(
        "/mascotas/",
        headers=cli_headers,
        json={
            "nombre_mascota": "Kira",
            "especie_mascota": "Perro",
            "raza_mascota": "Husky",
            "edad_mascota": 2,
        },
    )
    mascota_id = r_m.json()["id_mascota"]

    # Cita dentro de 4 horas (<24h)
    fecha_proxima = (datetime.now(timezone.utc) + timedelta(hours=4)).replace(
        second=0, microsecond=0
    )
    r_c = await client.post(
        "/citas/",
        headers=cli_headers,
        json={
            "fecha_hora_cita": fecha_proxima.isoformat(),
            "id_mascota": mascota_id,
            "id_veterinario": vet1_id,
            "motivo_cita": "Urgencia leve",
        },
    )
    assert r_c.status_code == 201, r_c.text
    cita_id = r_c.json()["id_cita"]

    # GET /notificaciones/ genera recordatorio automático para cliente y veterinario sin duplicarlo
    r_notifs1 = await client.get("/notificaciones/", headers=cli_headers)
    assert r_notifs1.status_code == 200
    recordatorios1 = [
        n
        for n in r_notifs1.json()
        if n["tipo"] == "recordatorio_cita" and f"#{cita_id}" in n["mensaje"]
    ]
    assert len(recordatorios1) == 1

    r_notifs2 = await client.get("/notificaciones/", headers=cli_headers)
    recordatorios2 = [
        n
        for n in r_notifs2.json()
        if n["tipo"] == "recordatorio_cita" and f"#{cita_id}" in n["mensaje"]
    ]
    assert len(recordatorios2) == 1

    r_notifs_vet = await client.get("/notificaciones/", headers=vet1_headers)
    assert any(
        n["tipo"] == "recordatorio_cita" and f"#{cita_id}" in n["mensaje"]
        for n in r_notifs_vet.json()
    )

    # Disponibilidad en fecha pasada no devuelve bloques disponibles
    ayer_str = (datetime.now(timezone.utc).date() - timedelta(days=1)).isoformat()
    r_disp_ayer = await client.get(
        f"/citas/disponibilidad?veterinario_id={vet1_id}&fecha={ayer_str}",
        headers=cli_headers,
    )
    assert r_disp_ayer.status_code == 200
    assert r_disp_ayer.json()["horarios_disponibles"] == []


@pytest.mark.asyncio
async def test_seguridad_hash_corrupto_y_validacion_settings(
    client: AsyncClient, db_session
):
    # Insertar usuario con hash corrupto en BD -> login devuelve 401 (no 500)
    async with db_session() as session:
        legacy_user = UsuarioModel(
            username_usuario="legacy_user",
            nombre_usuario="Legacy",
            apellido_usuario="Hash",
            telefono_usuario="04146666666",
            email_usuario="legacy@test.com",
            password_usuario="hash_corrupto_sin_formato",
            role_id=TipoRol.CLIENTE,
        )
        session.add(legacy_user)
        await session.commit()

    assert verificar_password("cualquier", "hash_corrupto_sin_formato") is False

    r_login = await client.post(
        "/auth/login",
        data={"username": "legacy_user", "password": "Password123"},
    )
    assert r_login.status_code == 401

    # Settings rechaza claves vacías, cortas o placeholders en producción
    with pytest.raises(ValidationError):
        Settings(_env_file=None, app_env="production", jwt_secret_key="")
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="production",
            jwt_secret_key="cambiar-esta-clave-secreta-en-env",
        )
    with pytest.raises(ValidationError):
        Settings(_env_file=None, app_env="production", jwt_secret_key="clave_corta")

    # Settings acepta clave >=32 caracteres y construye URL con caracteres especiales en db_password
    cfg = Settings(
        _env_file=None,
        app_env="production",
        jwt_secret_key="a" * 32,
        db_user="admin",
        db_password="p@ss/w:rd#123%?",
        db_host="localhost",
        db_port=5432,
        db_name="mascoclinic_db",
    )
    assert cfg.database_url.password == "p@ss/w:rd#123%?"
    assert cfg.database_url.drivername == "postgresql+asyncpg"


@pytest.mark.asyncio
async def test_cancelar_limpia_propuesta_y_autorizacion_antes_de_estado(
    client: AsyncClient,
):
    actores = await _crear_actores(client)
    cli1_headers = actores["cliente_headers"]
    vet1_id = actores["vet1"]["id_usuario"]
    vet1_headers = actores["vet1_headers"]

    # Segundo cliente ajeno a las citas de cliente 1
    r_cli2 = await client.post(
        "/auth/registro",
        json={
            "nombre_usuario": "Marcos",
            "apellido_usuario": "Ruiz",
            "telefono_usuario": "04147777777",
            "email_usuario": "marcos@test.com",
            "username_usuario": "marcos_cli",
            "password_usuario": "Cliente123",
        },
    )
    assert r_cli2.status_code == 201, r_cli2.text
    cli2_headers = await _login(client, "marcos_cli", "Cliente123")

    r_m = await client.post(
        "/mascotas/",
        headers=cli1_headers,
        json={
            "nombre_mascota": "Nala",
            "especie_mascota": "Gato",
            "raza_mascota": "Bengalí",
            "edad_mascota": 2,
        },
    )
    assert r_m.status_code == 201, r_m.text
    mascota_id = r_m.json()["id_mascota"]

    # Cita 1: proponer reprogramación y luego cancelar SIN nueva fecha_propuesta
    fecha1 = (datetime.now(timezone.utc) + timedelta(days=6)).replace(
        hour=10, minute=0, second=0, microsecond=0
    )
    r_c1 = await client.post(
        "/citas/",
        headers=cli1_headers,
        json={
            "fecha_hora_cita": fecha1.isoformat(),
            "id_mascota": mascota_id,
            "id_veterinario": vet1_id,
            "motivo_cita": "Control general",
        },
    )
    assert r_c1.status_code == 201, r_c1.text
    cita1_id = r_c1.json()["id_cita"]

    # Cliente ajeno sobre cita sin propuesta -> 403 (no 400)
    r_ajeno_sin_prop = await client.patch(
        f"/citas/{cita1_id}/aceptar-reprogramacion", headers=cli2_headers
    )
    assert r_ajeno_sin_prop.status_code == 403

    r_prop = await client.patch(
        f"/citas/{cita1_id}/proponer-reprogramacion",
        headers=vet1_headers,
        json={"fecha_propuesta": (fecha1 + timedelta(hours=2)).isoformat()},
    )
    assert r_prop.status_code == 200
    assert r_prop.json()["fecha_propuesta"] is not None
    assert r_prop.json()["propuesta_por_id"] == vet1_id

    # Cancelar sin proponer nueva fecha debe limpiar fecha_propuesta y propuesta_por_id
    r_cancel = await client.patch(
        f"/citas/{cita1_id}/cancelar",
        headers=cli1_headers,
        json={"motivo_cancelacion": "No podré asistir"},
    )
    assert r_cancel.status_code == 200, r_cancel.text
    assert r_cancel.json()["estado_cita"] == "cancelada"
    assert r_cancel.json()["fecha_propuesta"] is None
    assert r_cancel.json()["propuesta_por_id"] is None

    # Intento posterior de aceptar-reprogramacion por participante -> 400
    r_acc_post_cancel = await client.patch(
        f"/citas/{cita1_id}/aceptar-reprogramacion", headers=cli1_headers
    )
    assert r_acc_post_cancel.status_code == 400

    # Cita 2: completada -> cliente ajeno recibe 403 (no 409)
    fecha2 = (datetime.now(timezone.utc) + timedelta(days=7)).replace(
        hour=11, minute=0, second=0, microsecond=0
    )
    r_c2 = await client.post(
        "/citas/",
        headers=cli1_headers,
        json={
            "fecha_hora_cita": fecha2.isoformat(),
            "id_mascota": mascota_id,
            "id_veterinario": vet1_id,
            "motivo_cita": "Vacunación anual",
        },
    )
    assert r_c2.status_code == 201, r_c2.text
    cita2_id = r_c2.json()["id_cita"]

    assert (
        await client.patch(f"/citas/{cita2_id}/confirmar", headers=vet1_headers)
    ).status_code == 200
    assert (
        await client.post(
            "/registros/",
            headers=vet1_headers,
            json={
                "id_cita": cita2_id,
                "peso_mascota": 4.0,
                "sintomas_mascota": "Ninguno",
                "diagnostico_mascota": "Sana",
                "tratamiento_mascota": "Vacuna triple",
            },
        )
    ).status_code == 201

    r_ajeno_comp = await client.patch(
        f"/citas/{cita2_id}/aceptar-reprogramacion", headers=cli2_headers
    )
    assert r_ajeno_comp.status_code == 403
