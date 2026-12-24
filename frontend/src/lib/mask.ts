// Display helpers that hide personal data on screen. Call and WhatsApp
// buttons still use the real number; only the visible text is masked.

export function maskPhone(phone?: string | null): string {
  if (!phone) return "No phone";
  const digits = phone.replace(/[^0-9]/g, "");
  if (digits.length <= 4) return "••••";
  return `${phone.trim().startsWith("+") ? "+" : ""}${"•".repeat(Math.max(digits.length - 4, 3))}${digits.slice(-4)}`;
}

export function maskEmail(email?: string | null): string {
  if (!email) return "No email";
  const at = email.indexOf("@");
  if (at <= 0) return "••••";
  const local = email.slice(0, at);
  const domain = email.slice(at + 1);
  const shown = local.length <= 2 ? local.charAt(0) : local.slice(0, 2);
  return `${shown}${"•".repeat(Math.max(local.length - shown.length, 2))}@${domain}`;
}
