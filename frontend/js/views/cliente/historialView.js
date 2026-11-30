/**
 * Vista de Historial Médico y Biométrico para Clientes (RF03 — solo lectura).
 */

import { authState } from "../../auth.js";
import { icons } from "../../components/icons.js";
import { ROLES } from "../../config.js";
import { mascotaService } from "../../services/mascotaService.js";
import { registroService } from "../../services/registroService.js";
import { escapeHtml, formatDateTimeUtc } from "../../utils/format.js";

export async function renderClienteHistorialView(container, queryParams = new URLSearchParams()) {
  const user = authState.getUser();
  const isAdmin = user?.role_id === ROLES.ADMIN;
  let mascotas = [];
  let selectedPetId = Number(queryParams.get("mascota")) || null;
  let registros = [];

  async function init() {
    container.innerHTML = `<div class="loading-state"><div class="spinner"></div><p>Cargando mascotas e historial…</p></div>`;
    try {
      mascotas = (await mascotaService.listar()) || [];

      if (isAdmin && selectedPetId && !mascotas.some((m) => m.id_mascota === selectedPetId)) {
        try {
          const targetPet = await mascotaService.obtenerPorId(selectedPetId);
          if (targetPet) {
            mascotas.unshift(targetPet);
          }
        } catch {
          // Si la mascota no existe, continuar con el listado disponible
        }
      }

      if (mascotas.length === 0) {
        container.innerHTML = `
          <div class="page-header">
            <div>
              <h2>Historial Médico</h2>
              <p>Consulta los registros clínicos y biométricos de tus mascotas.</p>
            </div>
          </div>
          <div class="card">
            <div class="empty-state">
              ${icons.clipboard}
              <h3>No tienes mascotas registradas</h3>
              <p>Registra una mascota primero para consultar su historial médico.</p>
              <a href="#/cliente/mascotas" class="btn btn-primary">Ir a Mis Mascotas</a>
            </div>
          </div>
        `;
        return;
      }

      if (!selectedPetId || !mascotas.some((m) => m.id_mascota === selectedPetId)) {
        selectedPetId = mascotas[0].id_mascota;
      }

      await loadHistoryForSelectedPet();
    } catch (err) {
      container.innerHTML = `<div class="alert alert-danger">${escapeHtml(err.message)}</div>`;
    }
  }

  async function loadHistoryForSelectedPet() {
    drawLayout(true);
    try {
      registros = (await registroService.obtenerHistorialMascota(selectedPetId)) || [];
      // Ordenar más reciente primero
      registros.sort((a, b) => new Date(b.fecha_registro) - new Date(a.fecha_registro));
      drawLayout(false);
    } catch (err) {
      const content = document.getElementById("historial-content");
      if (content) {
        content.innerHTML = `<div class="alert alert-danger">${escapeHtml(err.message)}</div>`;
      }
    }
  }

  function drawLayout(isLoading) {
    const selectedPet = mascotas.find((m) => m.id_mascota === selectedPetId);
    const latest = registros[0] || null;

    container.innerHTML = `
      <div class="page-header">
        <div>
          <h2>Historial Médico y Biométrico</h2>
          <p>Vista de solo lectura con la evolución clínica de cada una de tus mascotas.</p>
        </div>
        <div class="flex items-center gap-2">
          <label class="form-label" for="historial-pet-select">Mascota:</label>
          <select id="historial-pet-select" class="form-control" style="min-width: 220px;">
            ${mascotas
              .map(
                (m) => `
              <option value="${m.id_mascota}" ${m.id_mascota === selectedPetId ? "selected" : ""}>
                ${escapeHtml(m.nombre_mascota)} · ${escapeHtml(m.especie_mascota)}
              </option>
            `
              )
              .join("")}
          </select>
        </div>
      </div>

      ${
        selectedPet
          ? `<div class="card mb-4">
               <div class="card-body flex justify-between items-center flex-wrap gap-3">
                 <div>
                   <h3>${escapeHtml(selectedPet.nombre_mascota)}</h3>
                   <p class="text-sm text-muted">
                     ${escapeHtml(selectedPet.especie_mascota)} · ${escapeHtml(
              selectedPet.raza_mascota
            )} · ${selectedPet.edad_mascota} ${selectedPet.edad_mascota === 1 ? "año" : "años"}
                   </p>
                 </div>
                 <span class="badge badge-info">Solo lectura</span>
               </div>
             </div>`
          : ""
      }

      <div id="historial-content">
        ${
          isLoading
            ? `<div class="loading-state"><div class="spinner"></div><p>Consultando registros médicos…</p></div>`
            : renderHistoryBody(latest)
        }
      </div>
    `;

    document.getElementById("historial-pet-select")?.addEventListener("change", async (e) => {
      selectedPetId = Number(e.target.value);
      await loadHistoryForSelectedPet();
    });
  }

  function renderHistoryBody(latest) {
    if (registros.length === 0) {
      return `
        <div class="card">
          <div class="empty-state">
            ${icons.heart}
            <h3>Sin registros médicos todavía</h3>
            <p>Cuando un veterinario complete una consulta de esta mascota, sus datos biométricos y tratamientos aparecerán aquí.</p>
          </div>
        </div>
      `;
    }

    return `
      <div class="grid-kpi mb-4">
        <div class="kpi-card kpi-primary">
          <span class="kpi-label">Consultas registradas</span>
          <span class="kpi-value">${registros.length}</span>
        </div>
        <div class="kpi-card kpi-success">
          <span class="kpi-label">Último peso</span>
          <span class="kpi-value">${latest.peso_mascota} kg</span>
        </div>
        <div class="kpi-card kpi-warning">
          <span class="kpi-label">Última temperatura</span>
          <span class="kpi-value">${
            latest.temperatura_mascota != null ? `${latest.temperatura_mascota} °C` : "—"
          }</span>
        </div>
        <div class="kpi-card kpi-primary">
          <span class="kpi-label">Última frec. cardíaca</span>
          <span class="kpi-value">${
            latest.frecuencia_cardiaca != null ? `${latest.frecuencia_cardiaca} lpm` : "—"
          }</span>
        </div>
      </div>

      <div class="timeline">
        ${registros
          .map(
            (reg) => `
          <article class="timeline-card">
            <div class="flex justify-between items-center flex-wrap gap-2">
              <strong>Registro #${reg.id_registro_medico} · Cita #${reg.id_cita}</strong>
              <span class="text-xs text-muted">${escapeHtml(formatDateTimeUtc(reg.fecha_registro))}</span>
            </div>

            <div class="metrics-row">
              <div class="metric-pill">
                <span class="text-muted">Peso</span>
                <strong>${reg.peso_mascota} kg</strong>
              </div>
              <div class="metric-pill">
                <span class="text-muted">Temperatura</span>
                <strong>${
                  reg.temperatura_mascota != null ? `${reg.temperatura_mascota} °C` : "No registrada"
                }</strong>
              </div>
              <div class="metric-pill">
                <span class="text-muted">Frecuencia cardíaca</span>
                <strong>${
                  reg.frecuencia_cardiaca != null ? `${reg.frecuencia_cardiaca} lpm` : "No registrada"
                }</strong>
              </div>
            </div>

            <div class="form-grid" style="gap: 0.65rem;">
              <div>
                <span class="text-xs font-bold text-muted">SÍNTOMAS</span>
                <p class="text-sm">${escapeHtml(reg.sintomas_mascota)}</p>
              </div>
              <div>
                <span class="text-xs font-bold text-muted">DIAGNÓSTICO</span>
                <p class="text-sm">${escapeHtml(reg.diagnostico_mascota)}</p>
              </div>
              <div>
                <span class="text-xs font-bold text-muted">TRATAMIENTO</span>
                <p class="text-sm">${escapeHtml(reg.tratamiento_mascota)}</p>
              </div>
            </div>
          </article>
        `
          )
          .join("")}
      </div>
    `;
  }

  await init();
}
