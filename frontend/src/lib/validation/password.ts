export type PasswordStrengthLevel = 0 | 1 | 2 | 3 | 4;

/**
 * Basit, açıklanabilir bir güç ölçümü (0-4). Kural tabanlıdır; sunucu politikasının
 * (harf + rakam, 8+ karakter) yerine geçmez, yalnızca kullanıcıya geri bildirim verir.
 */
export function getPasswordStrength(password: string): PasswordStrengthLevel {
  if (password.length === 0) return 0;

  let score = 0;
  if (password.length >= 8) score += 1;
  if (password.length >= 12) score += 1;
  if (/[a-z]/.test(password) && /[A-Z]/.test(password)) score += 1;
  if (/\d/.test(password) && /[^A-Za-z0-9]/.test(password)) score += 1;

  return Math.min(score, 4) as PasswordStrengthLevel;
}
