/**
 * Vista de Gestión de Inventario y Alertas de Stock (RF05, RF07).
 * CRUD completo de productos, reposición de stock, activación/desactivación y alertas.
 */

import { icons } from "../../components/icons.js";
import { openModal } from "../../components/modal.js";
import { notificationsController } from "../../components/notifications.js";
import { showToast } from "../../components/toast.js";
import { productoService } from "../../services/productoService.js";
import { escapeHtml, formatCurrency } from "../../utils/format.js";

export async function renderInventarioView(container) {
  let productos = [];
  let alertas = [];
  let searchQuery = "";
  let filterMode = "todos";

  async function loadAll() {
    container.innerHTML = `<div class="loading-state"><div class="spinner"></div><p>Cargando inventario…</p></div>`;
    try {
      const [prodsRes, alertasRes] = await Promise.all([
        productoService.listarTodos(),
        productoService.obtenerAlertasStock(),
      ]);
      productos = (prodsRes || []).sort((a, b) => a.producto_id - b.producto_id);
      alertas = alertasRes || [];
      draw();
    } catch (err) {
      container.innerHTML = `<div class="alert alert-danger">${escapeHtml(err.message)}</div>`;
    }
  }

  function openProductModal(product = null) {
    const isEdit = Boolean(product);
    openModal({
      title: isEdit ? `Editar producto #${product.producto_id}` : "Nuevo producto en inventario",
      bodyHtml: `
        <div id="prod-modal-err" class="alert alert-danger mb-4 hidden" role="alert"></div>
        <form id="prod-form" class="form-grid" novalidate>
          <div class="form-group">
            <label class="form-label" for="prod-nombre">Nombre del producto *</label>
            <input
              id="prod-nombre"
              name="nombre_producto"
              type="text"
              maxlength="100"
              class="form-control"
              value="${escapeHtml(product?.nombre_producto || "")}"
              required
            />
          </div>

          <div class="form-group">
            <label class="form-label" for="prod-desc">Descripción *</label>
            <textarea
              id="prod-desc"
              name="descripcion_producto"
              rows="3"
              maxlength="500"
              class="form-control"
              required
            >${escapeHtml(product?.descripcion_producto || "")}</textarea>
          </div>

          <div class="form-row-2">
            <div class="form-group">
              <label class="form-label" for="prod-precio">Precio ($) *</label>
              <input
                id="prod-precio"
                name="precio_producto"
                type="number"
                step="0.01"
                min="0.01"
                class="form-control"
                value="${product?.precio_producto ?? ""}"
                required
              />
            </div>
            <div class="form-group">
              <label class="form-label" for="prod-stock">Stock actual *</label>
              <input
                id="prod-stock"
                name="stock_producto"
                type="number"
                min="0"
                class="form-control"
                value="${product?.stock_producto ?? 0}"
                required
              />
            </div>
          </div>

          <div class="form-group">
            <label class="form-label" for="prod-min">Stock mínimo para alerta *</label>
            <input
              id="prod-min"
              name="stock_minimo"
              type="number"
              min="0"
              class="form-control"
              value="${product?.stock_minimo ?? 5}"
              required
            />
            <span class="form-help">Se emitirá alerta de stock bajo cuando las unidades sean menores o iguales a este umbral.</span>
          </div>

          <div class="flex justify-between gap-2 mt-2">
            <button type="button" class="btn btn-secondary" data-modal-close>Cancelar</button>
            <button type="submit" id="prod-submit-btn" class="btn btn-primary">
              ${isEdit ? "Guardar cambios" : "Crear producto"}
            </button>
          </div>
        </form>
      `,
      onMount(dialog, close) {
        const form = dialog.querySelector("#prod-form");
        const errBox = dialog.querySelector("#prod-modal-err");
        const submitBtn = dialog.querySelector("#prod-submit-btn");

        form.addEventListener("submit", async (e) => {
          e.preventDefault();
          errBox.classList.add("hidden");

          const fd = new FormData(form);
          const precioRaw = String(fd.get("precio_producto") ?? "").trim();
          const stockRaw = String(fd.get("stock_producto") ?? "").trim();
          const stockMinRaw = String(fd.get("stock_minimo") ?? "").trim();
          const precio = Number(precioRaw);
          const stock = Number(stockRaw);
          const stockMin = Number(stockMinRaw);

          const payload = {
            nombre_producto: String(fd.get("nombre_producto") || "").trim(),
            descripcion_producto: String(fd.get("descripcion_producto") || "").trim(),
            precio_producto: precio,
            stock_producto: stock,
            stock_minimo: stockMin,
          };

          if (
            !payload.nombre_producto ||
            !payload.descripcion_producto ||
            precioRaw === "" ||
            !Number.isFinite(precio) ||
            precio <= 0 ||
            stockRaw === "" ||
            !Number.isInteger(stock) ||
            stock < 0 ||
            stockMinRaw === "" ||
            !Number.isInteger(stockMin) ||
            stockMin < 0
          ) {
            errBox.textContent =
              "Verifica que nombre, descripción, precio (> 0) y stocks (enteros >= 0) sean válidos.";
            errBox.classList.remove("hidden");
            return;
          }

          submitBtn.disabled = true;
          try {
            if (isEdit) {
              await productoService.actualizar(product.producto_id, payload);
              showToast(`Producto "${payload.nombre_producto}" actualizado.`, "success");
            } else {
              await productoService.crear(payload);
              showToast(`Producto "${payload.nombre_producto}" agregado al inventario.`, "success");
            }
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

  function openRestockModal(product) {
    openModal({
      title: `Reponer stock — ${product.nombre_producto}`,
      bodyHtml: `
        <p class="text-sm text-muted mb-4">
          Stock actual: <strong>${product.stock_producto}</strong> · Mínimo: <strong>${product.stock_minimo}</strong>.
        </p>
        <div id="inv-rep-err" class="alert alert-danger mb-4 hidden" role="alert"></div>
        <form id="inv-rep-form" class="form-grid">
          <div class="form-group">
            <label class="form-label" for="inv-rep-qty">Cantidad a ingresar *</label>
            <input id="inv-rep-qty" name="cantidad" type="number" min="1" class="form-control" value="10" required />
          </div>
          <div class="form-group">
            <label class="form-label" for="inv-rep-motivo">Motivo *</label>
            <input id="inv-rep-motivo" name="motivo" type="text" maxlength="255" class="form-control" value="Reposición de inventario" required />
          </div>
          <div class="flex justify-between gap-2">
            <button type="button" class="btn btn-secondary" data-modal-close>Cancelar</button>
            <button type="submit" id="inv-rep-submit" class="btn btn-success">Confirmar reposición</button>
          </div>
        </form>
      `,
      onMount(dialog, close) {
        const form = dialog.querySelector("#inv-rep-form");
        const errBox = dialog.querySelector("#inv-rep-err");
        const submitBtn = dialog.querySelector("#inv-rep-submit");

        form.addEventListener("submit", async (e) => {
          e.preventDefault();
          errBox.classList.add("hidden");
          const fd = new FormData(form);
          const cantidadRaw = String(fd.get("cantidad") ?? "").trim();
          const cantidad = Number(cantidadRaw);
          const motivo = String(fd.get("motivo") || "").trim();
          if (cantidadRaw === "" || !Number.isInteger(cantidad) || cantidad <= 0 || !motivo) {
            errBox.textContent = "Ingresa una cantidad entera mayor a 0 y un motivo.";
            errBox.classList.remove("hidden");
            return;
          }
          submitBtn.disabled = true;
          try {
            await productoService.reponer(product.producto_id, { cantidad, motivo });
            showToast(`+${cantidad} unidades agregadas a "${product.nombre_producto}".`, "success");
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

  function getFilteredProducts() {
    const q = searchQuery.trim().toLowerCase();
    return productos.filter((p) => {
      const matchText =
        !q ||
        p.nombre_producto.toLowerCase().includes(q) ||
        (p.descripcion_producto || "").toLowerCase().includes(q);
      if (!matchText) return false;
      if (filterMode === "activos") return p.estado_producto;
      if (filterMode === "inactivos") return !p.estado_producto;
      if (filterMode === "alertas") {
        return p.estado_producto && p.stock_producto <= p.stock_minimo;
      }
      return true;
    });
  }

  function renderInventoryTable() {
    const tableWrap = document.getElementById("inv-table-wrap");
    if (!tableWrap) return;

    const filtered = getFilteredProducts();
    tableWrap.innerHTML =
      filtered.length === 0
        ? `<div class="empty-state">${icons.box}<h3>No hay productos para mostrar</h3></div>`
        : `<table class="table">
            <thead>
              <tr>
                <th>ID</th>
                <th>Producto</th>
                <th>Precio</th>
                <th>Stock / Mín.</th>
                <th>Nivel</th>
                <th>Estado</th>
                <th>Acciones</th>
              </tr>
            </thead>
            <tbody>
              ${filtered
                .map((p) => {
                  const stockBadge =
                    p.stock_producto === 0
                      ? `<span class="badge badge-danger">Agotado</span>`
                      : p.stock_producto <= p.stock_minimo
                      ? `<span class="badge badge-warning">Stock bajo</span>`
                      : `<span class="badge badge-success">Óptimo</span>`;
                  return `
                    <tr>
                      <td>#${p.producto_id}</td>
                      <td>
                        <div class="font-semibold">${escapeHtml(p.nombre_producto)}</div>
                        <div class="text-xs text-muted">${escapeHtml(
                          p.descripcion_producto || ""
                        )}</div>
                      </td>
                      <td class="font-semibold">${formatCurrency(p.precio_producto)}</td>
                      <td>
                        <strong>${p.stock_producto}</strong>
                        <span class="text-xs text-muted">/ mín. ${p.stock_minimo}</span>
                      </td>
                      <td>${stockBadge}</td>
                      <td>
                        <span class="badge ${p.estado_producto ? "badge-info" : "badge-neutral"}">
                          ${p.estado_producto ? "Activo" : "Inactivo"}
                        </span>
                      </td>
                      <td>
                        <div class="flex flex-wrap gap-1">
                          <button type="button" class="btn btn-success btn-sm" data-restock-prod="${p.producto_id}">
                            Reponer
                          </button>
                          <button type="button" class="btn btn-secondary btn-sm" data-edit-prod="${p.producto_id}">
                            Editar
                          </button>
                          ${
                            p.estado_producto
                              ? `<button type="button" class="btn btn-danger btn-sm" data-toggle-prod="${p.producto_id}" data-active="1">
                                   Desactivar
                                 </button>`
                              : `<button type="button" class="btn btn-primary btn-sm" data-toggle-prod="${p.producto_id}" data-active="0">
                                   Activar
                                 </button>`
                          }
                        </div>
                      </td>
                    </tr>
                  `;
                })
                .join("")}
            </tbody>
          </table>`;

    tableWrap.querySelectorAll("[data-edit-prod]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const prod = productos.find((p) => p.producto_id === Number(btn.dataset.editProd));
        if (prod) openProductModal(prod);
      });
    });

    tableWrap.querySelectorAll("[data-restock-prod]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const prod = productos.find((p) => p.producto_id === Number(btn.dataset.restockProd));
        if (prod) openRestockModal(prod);
      });
    });

    tableWrap.querySelectorAll("[data-toggle-prod]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const id = Number(btn.dataset.toggleProd);
        const isActive = btn.dataset.active === "1";
        btn.disabled = true;
        try {
          if (isActive) {
            await productoService.desactivar(id);
            showToast(`Producto #${id} desactivado.`, "info");
          } else {
            await productoService.activar(id);
            showToast(`Producto #${id} activado.`, "success");
          }
          await loadAll();
        } catch (err) {
          showToast(err.message, "error");
        } finally {
          btn.disabled = false;
        }
      });
    });
  }

  function draw() {
    container.innerHTML = `
      <div class="page-header">
        <div>
          <h2>Inventario y Alertas de Stock</h2>
          <p>Administra el catálogo de la tienda, umbrales mínimos y entradas de inventario.</p>
        </div>
        <button type="button" class="btn btn-primary" id="btn-new-product">
          ${icons.plus} Nuevo producto
        </button>
      </div>

      ${
        alertas.length > 0
          ? `<div class="alert alert-warning mb-4 flex-wrap">
               <div>
                 <strong>Alertas de stock activas (${alertas.length}):</strong>
                 <span class="text-xs">
                   ${alertas
                     .map(
                       (a) =>
                         `${escapeHtml(a.nombre_producto)} (${
                           a.nivel_alerta === "agotado" ? "Agotado" : `${a.stock_producto} uds.`
                         })`
                     )
                     .join(" · ")}
                 </span>
               </div>
               <button type="button" class="btn btn-warning btn-sm" id="btn-filter-alerts">
                 Filtrar alertas
               </button>
             </div>`
          : `<div class="alert alert-success mb-4">
               <span>Todos los productos activos mantienen niveles de stock por encima del mínimo.</span>
             </div>`
      }

      <div class="toolbar">
        <input
          id="inv-search"
          type="search"
          class="form-control"
          style="min-width: 240px; flex: 1;"
          placeholder="Buscar por nombre o descripción…"
          value="${escapeHtml(searchQuery)}"
        />
        <select id="inv-filter-mode" class="form-control" aria-label="Filtrar inventario">
          <option value="todos" ${filterMode === "todos" ? "selected" : ""}>Todos (${productos.length})</option>
          <option value="activos" ${filterMode === "activos" ? "selected" : ""}>Activos</option>
          <option value="inactivos" ${filterMode === "inactivos" ? "selected" : ""}>Inactivos</option>
          <option value="alertas" ${filterMode === "alertas" ? "selected" : ""}>Stock bajo / Agotados (${alertas.length})</option>
        </select>
      </div>

      <div class="card">
        <div class="table-responsive" id="inv-table-wrap"></div>
      </div>
    `;

    document.getElementById("btn-new-product")?.addEventListener("click", () => openProductModal());
    document.getElementById("btn-filter-alerts")?.addEventListener("click", () => {
      filterMode = "alertas";
      const filterSelect = document.getElementById("inv-filter-mode");
      if (filterSelect) filterSelect.value = filterMode;
      renderInventoryTable();
    });

    document.getElementById("inv-search")?.addEventListener("input", (e) => {
      searchQuery = e.target.value;
      renderInventoryTable();
    });

    document.getElementById("inv-filter-mode")?.addEventListener("change", (e) => {
      filterMode = e.target.value;
      renderInventoryTable();
    });

    renderInventoryTable();
  }

  await loadAll();
}
