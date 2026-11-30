/**
 * Punto de entrada principal del frontend de MascoClinic.
 */

import { setUnauthorizedHandler } from "./api.js";
import { authState } from "./auth.js";
import { notificationsController } from "./components/notifications.js";
import { showToast } from "./components/toast.js";
import { initRouter } from "./router.js";

let handlingUnauthorized = false;

setUnauthorizedHandler((message) => {
  if (handlingUnauthorized) return;
  handlingUnauthorized = true;
  notificationsController.reset();
  authState.logout();
  showToast(
    message || "Tu sesión ha expirado. Inicia sesión nuevamente.",
    "warning"
  );
  window.location.hash = "#/login";
  window.setTimeout(() => {
    handlingUnauthorized = false;
  }, 800);
});

async function bootstrapApp() {
  await authState.bootstrap();
  initRouter();
}

bootstrapApp();
