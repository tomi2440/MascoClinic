/**
 * Vista de Tienda Veterinaria, Carrito Interactivo y Mis Compras (RF05).
 */

import { authState } from "../../auth.js";
import { icons } from "../../components/icons.js";
import { notificationsController } from "../../components/notifications.js";
import { showToast } from "../../components/toast.js";
import { STORAGE_KEYS } from "../../config.js";
import { productoService } from "../../services/productoService.js";
import { ventaService } from "../../services/ventaService.js";
import {
  escapeHtml,
  formatCurrency,
  formatDateTimeUtc,
} from "../../utils/format.js";

function getCartKey(userId) {
  return `${STORAGE_KEYS.CART_PREFIX}${userId}`;
}

function loadCart(userId) {
  try {
    const raw = localStorage.getItem(getCartKey(userId));
    const parsed = raw ? JSON.parse(raw) : [];
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

function saveCart(userId, items) {
  localStorage.setItem(getCartKey(userId), JSON.stringify(items));
}

export async function renderTiendaView(container) {
  const user = authState.getUser();
  let activeTab = "catalogo";
  let products = [];
  let purchases = [];
  let searchQuery = "";
  let cart = loadCart(user.id_usuario);
  const productMap = new Map();

  async function loadData() {
    container.innerHTML = `<div class="loading-state"><div class="spinner"></div><p>Cargando tienda y compras…</p></div>`;
    try {
      const [prodRes, ventasRes] = await Promise.all([
        productoService.listarActivos(),
        ventaService.listarPorUsuario(user.id_usuario),
      ]);
      products = prodRes || [];
      purchases = (ventasRes || []).sort(
        (a, b) => new Date(b.fecha_venta) - new Date(a.fecha_venta)
      );

      productMap.clear();
      products.forEach((p) => productMap.set(p.producto_id, p));

      // Sincronizar carrito con stock actual
      cart = cart
        .map((item) => {
          const prod = productMap.get(item.producto_id);
          if (!prod || prod.stock_producto <= 0) return null;
          return {
            producto_id: prod.producto_id,
            cantidad: Math.min(item.cantidad, prod.stock_producto),
          };
        })
        .filter(Boolean);
      saveCart(user.id_usuario, cart);

      draw();
    } catch (err) {
      container.innerHTML = `<div class="alert alert-danger">${escapeHtml(err.message)}</div>`;
    }
  }

  function addToCart(productoId) {
    const prod = productMap.get(productoId);
    if (!prod || prod.stock_producto <= 0) {
      showToast("Este producto está agotado.", "warning");
      return;
    }
    const existing = cart.find((i) => i.producto_id === productoId);
    if (existing) {
      if (existing.cantidad >= prod.stock_producto) {
        showToast(`Solo hay ${prod.stock_producto} unidades disponibles.`, "warning");
        return;
      }
      existing.cantidad += 1;
    } else {
      cart.push({ producto_id: productoId, cantidad: 1 });
    }
    saveCart(user.id_usuario, cart);
    updateCatalogSection();
  }

  function updateCartQty(productoId, delta) {
    const prod = productMap.get(productoId);
    const existing = cart.find((i) => i.producto_id === productoId);
    if (!existing) return;
    const nextQty = existing.cantidad + delta;
    if (nextQty <= 0) {
      cart = cart.filter((i) => i.producto_id !== productoId);
    } else if (prod && nextQty > prod.stock_producto) {
      showToast(`Stock máximo alcanzado (${prod.stock_producto}).`, "warning");
      return;
    } else {
      existing.cantidad = nextQty;
    }
    saveCart(user.id_usuario, cart);
    updateCatalogSection();
  }

  function calculateCartTotal() {
    return cart.reduce((sum, item) => {
      const prod = productMap.get(item.producto_id);
      return sum + (prod ? Number(prod.precio_producto) * item.cantidad : 0);
    }, 0);
  }

  async function checkout() {
    if (cart.length === 0) return;
    const btn = document.getElementById("btn-checkout");
    if (btn) {
      btn.disabled = true;
      btn.textContent = "Procesando compra…";
    }
    try {
      const venta = await ventaService.crear({
        detalles: cart.map((i) => ({
          producto_id: i.producto_id,
          cantidad: i.cantidad,
        })),
      });
      cart = [];
      saveCart(user.id_usuario, cart);
      showToast(
        `¡Compra #${venta.venta_id} realizada por ${formatCurrency(venta.total_venta)}!`,
        "success"
      );
      activeTab = "compras";
      await loadData();
      notificationsController.refresh();
    } catch (err) {
      showToast(err.message, "error");
      if (btn) {
        btn.disabled = false;
        btn.textContent = "Confirmar compra";
      }
    }
  }

  function getFilteredProducts() {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return products;
    return products.filter(
      (p) =>
        p.nombre_producto.toLowerCase().includes(q) ||
        (p.descripcion_producto || "").toLowerCase().includes(q)
    );
  }

  function renderProductsGrid() {
    const gridWrap = document.getElementById("shop-products-wrap");
    if (!gridWrap) return;
    const filteredProducts = getFilteredProducts();

    gridWrap.innerHTML =
      filteredProducts.length === 0
        ? `<div class="card"><div class="empty-state">
             ${icons.shop}
             <h3>Sin productos disponibles</h3>
             <p>No encontramos productos activos que coincidan con tu búsqueda.</p>
           </div></div>`
        : `<div class="grid-cards">
            ${filteredProducts
              .map((p) => {
                const inCart = cart.find((i) => i.producto_id === p.producto_id)?.cantidad || 0;
                const outOfStock = p.stock_producto <= 0;
                const maxReached = inCart >= p.stock_producto;
                return `
                  <article class="card">
                    <div class="card-header">
                      <h3>${escapeHtml(p.nombre_producto)}</h3>
                      <span class="badge ${
                        outOfStock
                          ? "badge-danger"
                          : p.stock_producto <= p.stock_minimo
                          ? "badge-warning"
                          : "badge-success"
                      }">
                        ${outOfStock ? "Agotado" : `Stock: ${p.stock_producto}`}
                      </span>
                    </div>
                    <div class="card-body">
                      <p class="text-sm text-muted">${escapeHtml(
                        p.descripcion_producto || "Sin descripción"
                      )}</p>
                      <p class="mt-3" style="font-size: 1.25rem; font-weight: 700; color: var(--color-primary);">
                        ${formatCurrency(p.precio_producto)}
                      </p>
                    </div>
                    <div class="card-footer">
                      <button
                        type="button"
                        class="btn btn-primary btn-sm w-full"
                        data-add-cart="${p.producto_id}"
                        ${outOfStock || maxReached ? "disabled" : ""}
                      >
                        ${
                          outOfStock
                            ? "Sin stock"
                            : maxReached
                            ? `Máximo en carrito (${inCart})`
                            : inCart > 0
                            ? `Agregar otro (${inCart} en carrito)`
                            : "Agregar al carrito"
                        }
                      </button>
                    </div>
                  </article>
                `;
              })
              .join("")}
          </div>`;

    gridWrap.querySelectorAll("[data-add-cart]").forEach((btn) => {
      btn.addEventListener("click", () => addToCart(Number(btn.dataset.addCart)));
    });
  }

  function renderCartAside() {
    const cartWrap = document.getElementById("shop-cart-wrap");
    if (!cartWrap) return;
    const total = calculateCartTotal();

    cartWrap.innerHTML = `
      <div class="card-header">
        <h3 class="flex items-center gap-2">${icons.shop} Mi Carrito</h3>
        ${
          cart.length > 0
            ? `<button type="button" class="btn btn-ghost btn-sm" id="btn-clear-cart">Vaciar</button>`
            : ""
        }
      </div>
      <div class="card-body">
        ${
          cart.length === 0
            ? `<p class="text-sm text-muted">Tu carrito está vacío. Selecciona productos del catálogo para comenzar.</p>`
            : `
              <div>
                ${cart
                  .map((item) => {
                    const prod = productMap.get(item.producto_id);
                    if (!prod) return "";
                    const subtotal = Number(prod.precio_producto) * item.cantidad;
                    return `
                      <div class="cart-item">
                        <div>
                          <div class="font-semibold text-sm">${escapeHtml(prod.nombre_producto)}</div>
                          <div class="text-xs text-muted">
                            ${formatCurrency(prod.precio_producto)} c/u · Subtotal: <strong>${formatCurrency(
                      subtotal
                    )}</strong>
                          </div>
                        </div>
                        <div class="qty-control">
                          <button type="button" data-qty-minus="${prod.producto_id}" aria-label="Reducir cantidad">−</button>
                          <span>${item.cantidad}</span>
                          <button type="button" data-qty-plus="${prod.producto_id}" aria-label="Aumentar cantidad">+</button>
                        </div>
                      </div>
                    `;
                  })
                  .join("")}
              </div>
              <div class="flex justify-between items-center mt-4" style="font-size: 1.1rem;">
                <strong>Total a pagar</strong>
                <strong style="color: var(--color-primary);">${formatCurrency(total)}</strong>
              </div>
              <button type="button" id="btn-checkout" class="btn btn-primary btn-lg w-full mt-4">
                Confirmar compra
              </button>
            `
        }
      </div>
    `;

    cartWrap.querySelectorAll("[data-qty-minus]").forEach((btn) => {
      btn.addEventListener("click", () => updateCartQty(Number(btn.dataset.qtyMinus), -1));
    });
    cartWrap.querySelectorAll("[data-qty-plus]").forEach((btn) => {
      btn.addEventListener("click", () => updateCartQty(Number(btn.dataset.qtyPlus), 1));
    });
    cartWrap.querySelector("#btn-clear-cart")?.addEventListener("click", () => {
      cart = [];
      saveCart(user.id_usuario, cart);
      updateCatalogSection();
    });
    cartWrap.querySelector("#btn-checkout")?.addEventListener("click", checkout);
  }

  function updateCatalogSection() {
    const cartUnits = cart.reduce((acc, item) => acc + item.cantidad, 0);
    const catalogTabBtn = container.querySelector('[data-shop-tab="catalogo"]');
    if (catalogTabBtn) {
      catalogTabBtn.textContent = `Catálogo y Carrito (${cartUnits})`;
    }
    renderProductsGrid();
    renderCartAside();
  }

  function draw() {
    const cartUnits = cart.reduce((acc, item) => acc + item.cantidad, 0);

    container.innerHTML = `
      <div class="page-header">
        <div>
          <h2>Tienda y Mis Compras</h2>
          <p>Alimentos, medicamentos y accesorios veterinarios con disponibilidad actualizada.</p>
        </div>
      </div>

      <div class="tabs" role="tablist">
        <button type="button" class="tab-btn ${activeTab === "catalogo" ? "active" : ""}" data-shop-tab="catalogo">
          Catálogo y Carrito (${cartUnits})
        </button>
        <button type="button" class="tab-btn ${activeTab === "compras" ? "active" : ""}" data-shop-tab="compras">
          Mis Compras (${purchases.length})
        </button>
      </div>

      ${activeTab === "catalogo" ? renderCatalogShell() : renderPurchasesTab()}
    `;

    container.querySelectorAll("[data-shop-tab]").forEach((btn) => {
      btn.addEventListener("click", () => {
        activeTab = btn.getAttribute("data-shop-tab");
        draw();
      });
    });

    if (activeTab === "catalogo") {
      const searchInput = document.getElementById("shop-search");
      searchInput?.addEventListener("input", (e) => {
        searchQuery = e.target.value;
        renderProductsGrid();
      });
      renderProductsGrid();
      renderCartAside();
    }
  }

  function renderCatalogShell() {
    return `
      <div class="grid-sidebar-split">
        <section>
          <div class="toolbar">
            <input
              id="shop-search"
              type="search"
              class="form-control"
              style="min-width: 260px; flex: 1;"
              placeholder="Buscar producto por nombre o descripción…"
              value="${escapeHtml(searchQuery)}"
            />
          </div>

          <div id="shop-products-wrap"></div>
        </section>

        <aside id="shop-cart-wrap" class="card" aria-label="Carrito de compras"></aside>
      </div>
    `;
  }

  function renderPurchasesTab() {
    if (purchases.length === 0) {
      return `
        <div class="card">
          <div class="empty-state">
            ${icons.shop}
            <h3>Aún no has realizado compras</h3>
            <p>Explora el catálogo y agrega productos a tu carrito.</p>
          </div>
        </div>
      `;
    }

    return `
      <div class="form-grid">
        ${purchases
          .map(
            (v) => `
          <article class="card">
            <div class="card-header">
              <div class="flex items-center gap-2 flex-wrap">
                <h3>Compra #${v.venta_id}</h3>
                <span class="badge ${v.estado_venta ? "badge-success" : "badge-danger"}">
                  ${v.estado_venta ? "Activa" : "Anulada"}
                </span>
              </div>
              <div class="text-right">
                <strong>${formatCurrency(v.total_venta)}</strong>
                <div class="text-xs text-muted">${escapeHtml(formatDateTimeUtc(v.fecha_venta))}</div>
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
                  ${(v.detalle_ventas || [])
                    .map((d) => {
                      const prod = productMap.get(d.producto_id);
                      const nombre = prod ? prod.nombre_producto : `Producto #${d.producto_id}`;
                      return `
                        <tr>
                          <td>${escapeHtml(nombre)}</td>
                          <td>${d.cantidad}</td>
                          <td>${formatCurrency(d.precio_unitario)}</td>
                          <td class="font-semibold">${formatCurrency(
                            Number(d.precio_unitario) * d.cantidad
                          )}</td>
                        </tr>
                      `;
                    })
                    .join("")}
                </tbody>
              </table>
            </div>
          </article>
        `
          )
          .join("")}
      </div>
    `;
  }

  await loadData();
}
