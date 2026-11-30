/**
 * Utilidades de formateo seguro y protección anti-XSS.
 */

const HTML_ESCAPE_MAP = {
  "&": "&amp;",
  "<": "&lt;",
  ">": "&gt;",
  '"': "&quot;",
  "'": "&#39;",
};

export function escapeHtml(value) {
  if (value === null || value === undefined) return "";
  return String(value).replace(/[&<>"']/g, (char) => HTML_ESCAPE_MAP[char]);
}

export function formatCurrency(amount) {
  const num = Number(amount ?? 0);
  return new Intl.NumberFormat("es-CO", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(Number.isFinite(num) ? num : 0);
}

/**
 * Normaliza cualquier fecha ISO devuelta por FastAPI como UTC para mantener
 * sincronía exacta con los bloques horarios del backend (08:00-18:00 UTC).
 */
export function parseUtcDate(isoString) {
  if (!isoString) return null;
  const raw = String(isoString).trim();
  const hasTz = /[zZ]|[+-]\d{2}:\d{2}$/.test(raw);
  const normalized = hasTz ? raw : `${raw}Z`;
  const date = new Date(normalized);
  return Number.isNaN(date.getTime()) ? null : date;
}

export function formatDateTimeUtc(isoString) {
  const date = parseUtcDate(isoString);
  if (!date) return "—";
  return new Intl.DateTimeFormat("es-ES", {
    timeZone: "UTC",
    year: "numeric",
    month: "short",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).format(date);
}

export function formatDateUtc(isoString) {
  const date = parseUtcDate(isoString);
  if (!date) return "—";
  return new Intl.DateTimeFormat("es-ES", {
    timeZone: "UTC",
    year: "numeric",
    month: "short",
    day: "2-digit",
  }).format(date);
}

export function formatTimeUtc(isoString) {
  const date = parseUtcDate(isoString);
  if (!date) return "—";
  const hh = String(date.getUTCHours()).padStart(2, "0");
  const mm = String(date.getUTCMinutes()).padStart(2, "0");
  return `${hh}:${mm}`;
}

export function toUtcDateKey(isoOrDate) {
  const date =
    isoOrDate instanceof Date ? isoOrDate : parseUtcDate(isoOrDate);
  if (!date) return "";
  const y = date.getUTCFullYear();
  const m = String(date.getUTCMonth() + 1).padStart(2, "0");
  const d = String(date.getUTCDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

export function todayUtcDateKey() {
  return toUtcDateKey(new Date());
}

/**
 * Construye una fecha ISO UTC a partir de fecha (YYYY-MM-DD) y hora (HH:MM).
 */
export function buildUtcIso(dateStr, timeStr) {
  if (!dateStr || !timeStr) return null;
  return `${dateStr}T${timeStr}:00Z`;
}

export function getInitials(nombre = "", apellido = "") {
  const a = (nombre || "").trim().charAt(0).toUpperCase();
  const b = (apellido || "").trim().charAt(0).toUpperCase();
  return `${a}${b}` || "MC";
}
