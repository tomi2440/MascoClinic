/**
 * Validaciones del lado del cliente alineadas con los schemas Pydantic del backend.
 */

export function evaluatePasswordRules(password = "") {
  return {
    minLength: password.length >= 8,
    hasUpper: /[A-Z]/.test(password),
    hasLower: /[a-z]/.test(password),
    hasDigit: /\d/.test(password),
  };
}

export function isPasswordStrong(password = "") {
  const rules = evaluatePasswordRules(password);
  return rules.minLength && rules.hasUpper && rules.hasLower && rules.hasDigit;
}

export function validatePhone(phone = "") {
  const cleaned = phone.trim();
  return cleaned.length >= 10 && cleaned.length <= 15;
}

export function validateUsername(username = "") {
  const cleaned = username.trim();
  return cleaned.length >= 3 && cleaned.length <= 20;
}

export function validateEmail(email = "") {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim());
}
