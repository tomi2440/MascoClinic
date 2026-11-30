/**
 * Dashboard Financiero y Gestión de Ventas / Movimientos (RF05, RF07).
 */

import { icons } from "../../components/icons.js";
import { openModal } from "../../components/modal.js";
import { notificationsController } from "../../components/notifications.js";
import { showToast } from "../../components/toast.js";
import { TIPO_MOVIMIENTO_LABELS } from "../../config.js";
import { productoService } from "../../services/productoService.js";
import { ventaService } from "../../services/ventaService.js";
import {
  escapeHtml,
  formatCurrency,
  formatDateTimeUtc,
} from "../../utils/format.js";

function extractVentaIdsFromMovements(movimientos) {
  const ids = new Set();
  const regex = /venta\s*#(\d+)/i;
  movimientos.forEach((m) => {
    const match = regex.exec(m.motivo || "");
    if (match) ids.add(Number(match[1]));
  });
  return [...ids].sort((a, b) => b - a);
}

export async function renderFinanzasDashboardView(container) {
  let resumen = null;
  let alertas = [];
  let movimientos = [];
  let productos = [];
  let ventas = [];
  let recentVentas = [];
  let filteredCustomerId = null;
  let movFilter = "todos";
  const productMap = new Map();

  async function loadAll() {
    container.innerHTML = `<div class="loading-state"><div class="spinner"></div><p>Cargando métricas financieras…</p></div>`;
    try {
      const [resumenRes, alertasRes, movsRes, prodsRes] = await Promise.all([
        ventaService.obtenerResumenFinanciero(),
        productoService.obtenerAlertasStock(),
        ventaService.obtenerMovimientos(),
        productoService.listarTodos(),
      ]);

      resumen = resumenRes;
      alertas = alertasRes || [];
      movimientos = movsRes || [];
      productos = prodsRes || [];

      productMap.clear();
      productos.forEach((p) => productMap.set(p.producto_id, p));

      // Cargar las ventas recientes detectadas en el historial de movimientos (hasta 25)
      const ventaIds = extractVentaIdsFromMovements(movimientos).slice(0, 25);
      const settledVentas = await Promise.allSettled(
        ventaIds.map((id) => ventaService.obtenerPorId(id))
      );
      recentVentas = settledVentas
        .filter((r) => r.status === "fulfilled" && r.value)
        .map((r) => r.value)
        .sort((a, b) => b.venta_id - a.venta_id);
      ventas = [...recentVentas];
      filteredCustomerId = null;

      draw();
    } catch (err) {
      container.innerHTML = `<div class="alert alert-danger">${escapeHtml(err.message)}</div>`;
    }
  }

  function getProductName(id) {
    const p = productMap.get(id);
    return p ? p.nombre_producto : `Producto #${id}`;
  }

  function openQuickRestockModal(alerta) {
    openModal({
      title: `Reponer stock — ${alerta.nombre_producto}`,
      bodyHtml: `
        <p class="text-sm text-muted mb-4">
          Stock actual: <strong>${alerta.stock_producto}</strong> · Stock mínimo configurado: <strong>${alerta.stock_minimo}</strong>.
        </p>
        <div id="dash-reponer-err" class="alert alert-danger mb-4 hidden" role="alert"></div>
        <form id="dash-reponer-form" class="form-grid">
          <div class="form-group">
            <label class="form-label" for="dash-rep-cant">Unidades a ingresar *</label>
            <input id="dash-rep-cant" name="cantidad" type="number" min="1" class="form-control" value="${Math.max(
              10,
              alerta.stock_minimo * 2
            )}" required />
          </div>
          <div class="form-group">
            <label class="form-label" for="dash-rep-motivo">Motivo *</label>
            <input id="dash-rep-motivo" name="motivo" type="text" maxlength="255" class="form-control" value="Reposición por alerta de stock" required />
          </div>
          <div class="flex justify-between gap-2">
            <button type="button" class="btn btn-secondary" data-modal-close>Cancelar</button>
            <button type="submit" id="dash-rep-submit" class="btn btn-primary">Registrar entrada</button>
          </div>
        </form>
      `,
      onMount(dialog, close) {
        const form = dialog.querySelector("#dash-reponer-form");
        const errBox = dialog.querySelector("#dash-reponer-err");
        const submitBtn = dialog.querySelector("#dash-rep-submit");
        form.addEventListener("submit", async (e) => {
          e.preventDefault();
          errBox.classList.add("hidden");
          const fd = new FormData(form);
          const cantidadRaw = String(fd.get("cantidad") ?? "").trim();
          const cantidad = Number(cantidadRaw);
          const motivo = String(fd.get("motivo") || "").trim();
          if (cantidadRaw === "" || !Number.isInteger(cantidad) || cantidad <= 0 || !motivo) {
            errBox.textContent = "Ingresa una cantidad entera mayor a 0 y un motivo válido.";
            errBox.classList.remove("hidden");
            return;
          }
          submitBtn.disabled = true;
          try {
            await productoService.reponer(alerta.producto_id, {
              cantidad,
              motivo,
            });
            showToast(`Stock repuesto para "${alerta.nombre_producto}".`, "success");
            close();
            await loadAll();
            notificationsController.refresh();
          } catch (err) {
            errBox.textContent = err.message;
            errBox.classList.remove("hidden");
          } finally {
            submitBtn.disabled = false;
          }
        });
      },
    });
  }

  function openSaleDetailModal(venta) {
    openModal({
      title: `Detalle de Venta #${venta.venta_id}`,
      size: "lg",
      bodyHtml: `
        <div class="flex justify-between items-center flex-wrap gap-2 mb-4">
          <div class="text-sm">
            <div><strong>Cliente ID:</strong> #${venta.usuario_id}</div>
            <div><strong>Fecha:</strong> ${escapeHtml(formatDateTimeUtc(venta.fecha_venta))}</div>
          </div>
          <div style="text-align: right;">
            <span class="badge ${venta.estado_venta ? "badge-success" : "badge-danger"}">
              ${venta.estado_venta ? "Activa" : "Anulada"}
            </span>
            <div class="mt-2 font-bold" style="font-size: 1.2rem;">${formatCurrency(
              venta.total_venta
            )}</div>
          </div>
        </div>

        <div class="table-responsive">
          <table class="table">
            <thead>
              <tr>
                <th>Producto</th>
                <th>Cantidad</th>
                <th>Precio Unit.</th>
                <th>Subtotal</th>
              </tr>
            </thead>
            <tbody>
              ${(venta.detalle_ventas || [])
                .map(
                  (d) => `
                <tr>
                  <td>${escapeHtml(getProductName(d.producto_id))}</td>
                  <td>${d.cantidad}</td>
                  <td>${formatCurrency(d.precio_unitario)}</td>
                  <td class="font-semibold">${formatCurrency(
                    Number(d.precio_unitario) * d.cantidad
                  )}</td>
                </tr>
              `
                )
                .join("")}
            </tbody>
          </table>
        </div>
      `,
      footerHtml: venta.estado_venta
        ? `<button type="button" class="btn btn-secondary" data-modal-close>Cerrar</button>
           <button type="button" class="btn btn-danger" id="modal-anular-venta-btn">Anular venta y restaurar stock</button>`
        : `<button type="button" class="btn btn-secondary" data-modal-close>Cerrar</button>`,
      onMount(dialog, close) {
        const cancelBtn = dialog.querySelector("#modal-anular-venta-btn");
        cancelBtn?.addEventListener("click", async () => {
          if (
            !window.confirm(
              `¿Anular la venta #${venta.venta_id}? Esta acción restaurará el stock de todos sus productos.`
            )
          ) {
            return;
          }
          cancelBtn.disabled = true;
          try {
            await ventaService.anular(venta.venta_id);
            showToast(`Venta #${venta.venta_id} anulada y stock restaurado.`, "success");
            close();
            await loadAll();
            notificationsController.refresh();
          } catch (err) {
            showToast(err.message, "error");
          } finally {
            cancelBtn.disabled = false;
          }
        });
      },
    });
  }

  function draw() {
    const filteredMovs =
      movFilter === "todos"
        ? movimientos
        : movimientos.filter((m) => m.tipo_movimiento === movFilter);

    container.innerHTML = `
      <div class="page-header">
        <div>
          <h2>Dashboard Financiero</h2>
          <p>Resumen de ingresos, ventas, alertas de inventario y trazabilidad de movimientos.</p>
        </div>
        <div class="flex flex-wrap gap-2">
          <a href="#/finanzas/inventario" class="btn btn-primary">
            ${icons.box} Gestionar inventario
          </a>
          <button type="button" class="btn btn-secondary" id="fin-refresh-btn">
            ${icons.refresh} Actualizar
          </button>
        </div>
      </div>

      ${
        alertas.length > 0
          ? `<div class="alert alert-danger mb-4 flex-wrap">
               <div>
                 <strong class="flex items-center gap-2">${icons.alert} Atención: ${alertas.length} producto(s) requieren reposición de stock</strong>
                 <div class="flex flex-wrap gap-2 mt-2">
                   ${alertas
                     .map(
                       (a) => `
                     <button
                       type="button"
                       class="btn btn-sm ${a.nivel_alerta === "agotado" ? "btn-danger" : "btn-warning"}"
                       data-quick-restock="${a.producto_id}"
                     >
                       ${escapeHtml(a.nombre_producto)}: ${a.stock_producto}/${a.stock_minimo} (${
                         a.nivel_alerta === "agotado" ? "AGOTADO" : "BAJO"
                       }) · Reponer
                     </button>
                   `
                     )
                     .join("")}
                 </div>
               </div>
             </div>`
          : ""
      }

      <section class="grid-kpi mb-4" aria-label="Indicadores financieros">
        <div class="kpi-card kpi-success">
          <span class="kpi-label">Ingresos totales</span>
          <span class="kpi-value">${formatCurrency(resumen?.ingresos_totales)}</span>
        </div>
        <div class="kpi-card kpi-primary">
          <span class="kpi-label">Ventas activas</span>
          <span class="kpi-value">${resumen?.total_ventas_activas ?? 0}</span>
        </div>
        <div class="kpi-card kpi-danger">
          <span class="kpi-label">Ventas anuladas</span>
          <span class="kpi-value">${resumen?.total_ventas_anuladas ?? 0}</span>
        </div>
        <div class="kpi-card kpi-primary">
          <span class="kpi-label">Entradas de stock</span>
          <span class="kpi-value">+${resumen?.total_entradas_stock ?? 0}</span>
        </div>
        <div class="kpi-card kpi-warning">
          <span class="kpi-label">Salidas de stock</span>
          <span class="kpi-value">-${resumen?.total_salidas_stock ?? 0}</span>
        </div>
        <div class="kpi-card kpi-danger">
          <span class="kpi-label">Stock bajo / Agotados</span>
          <span class="kpi-value">${resumen?.productos_stock_bajo ?? 0} / ${
      resumen?.productos_agotados ?? 0
    }</span>
        </div>
      </section>

      <div class="grid-2">
        <section class="card">
          <div class="card-header">
            <h3>Ventas y Anulaciones</h3>
            <div class="flex flex-wrap gap-2">
              <form id="lookup-sale-form" class="flex gap-1">
                <input id="lookup-sale-id" type="number" min="1" class="form-control" style="width: 105px;" placeholder="Venta ID" required />
                <button type="submit" class="btn btn-secondary btn-sm">Ver</button>
              </form>
              <form id="lookup-user-sales-form" class="flex gap-1">
                <input id="lookup-user-sales-id" type="number" min="1" class="form-control" style="width: 115px;" placeholder="Cliente ID" value="${
                  filteredCustomerId ?? ""
                }" required />
                <button type="submit" class="btn btn-secondary btn-sm">Historial</button>
              </form>
            </div>
          </div>
          ${
            filteredCustomerId !== null
              ? `<div class="alert alert-info items-center flex-wrap" style="margin: var(--space-3) var(--space-4) 0;">
                   <span>Mostrando historial de ventas del <strong>Cliente #${filteredCustomerId}</strong> (${ventas.length}).</span>
                   <button type="button" class="btn btn-secondary btn-sm" id="btn-reset-sales-filter">
                     Volver a ventas recientes
                   </button>
                 </div>`
              : ""
          }
          <div class="table-responsive">
            ${
              ventas.length === 0
                ? `<div class="empty-state"><p>No se han registrado ventas todavía.</p></div>`
                : `<table class="table">
                    <thead>
                      <tr>
                        <th>ID</th>
                        <th>Cliente</th>
                        <th>Fecha</th>
                        <th>Total</th>
                        <th>Estado</th>
                        <th>Acciones</th>
                      </tr>
                    </thead>
                    <tbody>
                      ${ventas
                        .map(
                          (v) => `
                        <tr>
                          <td class="font-semibold">#${v.venta_id}</td>
                          <td>Usuario #${v.usuario_id}</td>
                          <td class="text-xs">${escapeHtml(formatDateTimeUtc(v.fecha_venta))}</td>
                          <td class="font-semibold">${formatCurrency(v.total_venta)}</td>
                          <td>
                            <span class="badge ${v.estado_venta ? "badge-success" : "badge-danger"}">
                              ${v.estado_venta ? "Activa" : "Anulada"}
                            </span>
                          </td>
                          <td>
                            <div class="flex gap-1">
                              <button type="button" class="btn btn-secondary btn-sm" data-view-sale="${v.venta_id}">
                                Detalle
                              </button>
                              ${
                                v.estado_venta
                                  ? `<button type="button" class="btn btn-danger btn-sm" data-cancel-sale="${v.venta_id}">
                                       Anular
                                     </button>`
                                  : ""
                              }
                            </div>
                          </td>
                        </tr>
                      `
                        )
                        .join("")}
                    </tbody>
                  </table>`
            }
          </div>
        </section>

        <section class="card">
          <div class="card-header">
            <h3>Movimientos de Inventario (${filteredMovs.length})</h3>
            <select id="mov-type-filter" class="form-control" style="width: auto;" aria-label="Filtrar movimientos">
              <option value="todos" ${movFilter === "todos" ? "selected" : ""}>Todos</option>
              <option value="entrada" ${movFilter === "entrada" ? "selected" : ""}>Entradas</option>
              <option value="salida" ${movFilter === "salida" ? "selected" : ""}>Salidas</option>
              <option value="anulacion" ${movFilter === "anulacion" ? "selected" : ""}>Anulaciones</option>
            </select>
          </div>
          <div class="table-responsive">
            ${
              filteredMovs.length === 0
                ? `<div class="empty-state"><p>No hay movimientos de inventario para este filtro.</p></div>`
                : `<table class="table">
                    <thead>
                      <tr>
                        <th>Fecha</th>
                        <th>Producto</th>
                        <th>Tipo</th>
                        <th>Cant.</th>
                        <th>Motivo</th>
                      </tr>
                    </thead>
                    <tbody>
                      ${filteredMovs
                        .map((m) => {
                          const badgeClass =
                            m.tipo_movimiento === "entrada"
                              ? "badge-success"
                              : m.tipo_movimiento === "salida"
                              ? "badge-warning"
                              : "badge-info";
                          return `
                            <tr>
                              <td class="text-xs">${escapeHtml(formatDateTimeUtc(m.fecha_movimiento))}</td>
                              <td class="font-semibold">${escapeHtml(getProductName(m.producto_id))}</td>
                              <td>
                                <span class="badge ${badgeClass}">
                                  ${escapeHtml(
                                    TIPO_MOVIMIENTO_LABELS[m.tipo_movimiento] || m.tipo_movimiento
                                  )}
                                </span>
                              </td>
                              <td class="font-bold">${m.cantidad}</td>
                              <td class="text-xs text-muted">${escapeHtml(m.motivo || "—")}</td>
                            </tr>
                          `;
                        })
                        .join("")}
                    </tbody>
                  </table>`
            }
          </div>
        </section>
      </div>
    `;

    document.getElementById("fin-refresh-btn")?.addEventListener("click", loadAll);

    document.getElementById("mov-type-filter")?.addEventListener("change", (e) => {
      movFilter = e.target.value;
      draw();
    });

    container.querySelectorAll("[data-quick-restock]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const id = Number(btn.dataset.quickRestock);
        const alerta = alertas.find((a) => a.producto_id === id);
        if (alerta) openQuickRestockModal(alerta);
      });
    });

    container.querySelectorAll("[data-view-sale]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const sale = ventas.find((v) => v.venta_id === Number(btn.dataset.viewSale));
        if (sale) openSaleDetailModal(sale);
      });
    });

    container.querySelectorAll("[data-cancel-sale]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const id = Number(btn.dataset.cancelSale);
        if (!window.confirm(`¿Anular la venta #${id} y devolver el stock al inventario?`)) {
          return;
        }
        btn.disabled = true;
        try {
          await ventaService.anular(id);
          showToast(`Venta #${id} anulada correctamente.`, "success");
          await loadAll();
          notificationsController.refresh();
        } catch (err) {
          showToast(err.message, "error");
        } finally {
          btn.disabled = false;
        }
      });
    });

    document.getElementById("btn-reset-sales-filter")?.addEventListener("click", () => {
      filteredCustomerId = null;
      ventas = [...recentVentas];
      draw();
    });

    document.getElementById("lookup-sale-form")?.addEventListener("submit", async (e) => {
      e.preventDefault();
      const id = Number(document.getElementById("lookup-sale-id")?.value);
      if (!id) return;
      try {
        const sale = await ventaService.obtenerPorId(id);
        openSaleDetailModal(sale);
      } catch (err) {
        showToast(err.message, "error");
      }
    });

    document.getElementById("lookup-user-sales-form")?.addEventListener("submit", async (e) => {
      e.preventDefault();
      const userId = Number(document.getElementById("lookup-user-sales-id")?.value);
      if (!userId) return;
      try {
        const userSales = (await ventaService.listarPorUsuario(userId)) || [];
        if (userSales.length === 0) {
          showToast(`El usuario #${userId} no registra compras.`, "info");
          return;
        }
        filteredCustomerId = userId;
        ventas = userSales.sort((a, b) => b.venta_id - a.venta_id);
        showToast(`Mostrando ${ventas.length} venta(s) del cliente #${userId}.`, "info");
        draw();
      } catch (err) {
        showToast(err.message, "error");
      }
    });
  }

  await loadAll();
}
