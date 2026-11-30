/**
 * Cliente HTTP centralizado basado en la API nativa fetch.
 * - Adjunta automáticamente Authorization: Bearer <token>.
 * - Extrae mensajes claros del campo `detail` de FastAPI (incluyendo errores 422).
 * - Dispara el manejador de sesión expirada ante respuestas 401 autenticadas.
 */

import { API_BASE_URL, STORAGE_KEYS } from "./config.js";

let onUnauthorizedCallback = null;

export class ApiError extends Error {
  constructor(message, status, details = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.details = details;
  }
}

export function setUnauthorizedHandler(callback) {
  onUnauthorizedCallback = callback;
}

export function getStoredToken() {
  return localStorage.getItem(STORAGE_KEYS.TOKEN);
}

/**
 * Convierte respuestas de error de FastAPI (string o lista de errores Pydantic 422)
 * en un mensaje legible en español para mostrar al usuario.
 */
export function extractApiErrorMessage(payload, fallbackStatus) {
  if (!payload) {
    return fallbackStatus
      ? `Error del servidor (HTTP ${fallbackStatus}).`
      : "No fue posible conectar con el servidor.";
  }

  if (typeof payload.detail === "string") {
    return payload.detail;
  }

  if (Array.isArray(payload.detail) && payload.detail.length > 0) {
    return payload.detail
      .map((err) => {
        const field = Array.isArray(err.loc)
          ? err.loc.filter((p) => p !== "body").join(".")
          : "";
        const msg = err.msg || "Valor inválido";
        return field ? `${field}: ${msg}` : msg;
      })
      .join(" | ");
  }

  if (typeof payload.message === "string") {
    return payload.message;
  }

  return `Error en la solicitud (HTTP ${fallbackStatus || 500}).`;
}

/**
 * Realiza una petición HTTP contra el backend de MascoClinic.
 * @param {string} endpoint Ruta relativa (ej. "/citas/")
 * @param {object} options Configuración: method, body, formUrlEncoded, auth, headers
 */
export async function apiRequest(
  endpoint,
  {
    method = "GET",
    body = undefined,
    formUrlEncoded = false,
    auth = true,
    suppressUnauthorizedHandler = false,
    headers = {},
  } = {}
) {
  const url = `${API_BASE_URL}${endpoint}`;
  const finalHeaders = {
    Accept: "application/json",
    ...headers,
  };

  if (auth) {
    const token = getStoredToken();
    if (token) {
      finalHeaders.Authorization = `Bearer ${token}`;
    }
  }

  let fetchBody;
  if (body !== undefined && body !== null) {
    if (formUrlEncoded) {
      const params = new URLSearchParams();
      Object.entries(body).forEach(([key, value]) => {
        if (value !== undefined && value !== null) {
          params.append(key, String(value));
        }
      });
      fetchBody = params.toString();
      finalHeaders["Content-Type"] = "application/x-www-form-urlencoded";
    } else {
      fetchBody = JSON.stringify(body);
      finalHeaders["Content-Type"] = "application/json";
    }
  }

  let response;
  try {
    response = await fetch(url, {
      method,
      headers: finalHeaders,
      body: fetchBody,
    });
  } catch {
    throw new ApiError(
      `No se pudo conectar con el servidor de MascoClinic (${API_BASE_URL}). Verifica que el backend esté en ejecución.`,
      0
    );
  }

  let data = null;
  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    try {
      data = await response.json();
    } catch {
      data = null;
    }
  }

  if (!response.ok) {
    const message = extractApiErrorMessage(data, response.status);
    if (
      response.status === 401 &&
      auth &&
      !suppressUnauthorizedHandler &&
      onUnauthorizedCallback
    ) {
      onUnauthorizedCallback(message);
    }
    throw new ApiError(message, response.status, data?.detail ?? null);
  }

  return data;
}
