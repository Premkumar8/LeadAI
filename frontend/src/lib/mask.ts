// Display helpers for contact details. The app is behind the staff sign-in,
// so phone numbers and emails are shown in full on every page.

export function maskPhone(phone?: string | null): string {
  return phone?.trim() || "No phone";
}

export function maskEmail(email?: string | null): string {
  return email?.trim() || "No email";
}
