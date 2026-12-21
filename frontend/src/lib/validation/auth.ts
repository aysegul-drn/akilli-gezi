import { z } from 'zod';

import { messages } from '@/i18n/tr';

// Kurallar backend (app/schemas/user.py) ile aynıdır; istemci doğrulaması ilk savunma hattıdır,
// sunucu her zaman yeniden doğrular.
export const PASSWORD_MIN_LENGTH = 8;
export const PASSWORD_MAX_LENGTH = 128;
export const DISPLAY_NAME_MAX_LENGTH = 100;

const { validation } = messages;
const E164_PATTERN = /^\+[1-9]\d{1,14}$/;
const PHONE_SEPARATORS = /[\s().-]/g;

/** Boşluk, parantez ve tire çıkarılır; sonuç E.164 biçiminde olmalıdır. */
export function normalizePhone(value: string): string {
  return value.replace(PHONE_SEPARATORS, '');
}

const emailField = z.string().trim().min(1, validation.required).email(validation.emailInvalid);

const passwordField = z
  .string()
  .min(PASSWORD_MIN_LENGTH, validation.passwordMin)
  .max(PASSWORD_MAX_LENGTH, validation.passwordMax)
  .refine((value) => /[A-Za-z]/.test(value) && /\d/.test(value), {
    message: validation.passwordNeedsLetterAndDigit,
  });

export const loginSchema = z.object({
  email: emailField,
  password: z.string().min(1, validation.required),
});

export const registerSchema = z
  .object({
    displayName: z
      .string()
      .trim()
      .min(1, validation.required)
      .max(DISPLAY_NAME_MAX_LENGTH, validation.displayNameTooLong),
    email: emailField,
    phone: z
      .string()
      .refine((value) => value.trim() === '' || E164_PATTERN.test(normalizePhone(value)), {
        message: validation.phoneInvalid,
      }),
    password: passwordField,
    passwordConfirm: z.string().min(1, validation.required),
  })
  .refine((data) => data.password === data.passwordConfirm, {
    path: ['passwordConfirm'],
    message: validation.passwordMismatch,
  });

export type LoginFormValues = z.infer<typeof loginSchema>;
export type RegisterFormValues = z.infer<typeof registerSchema>;
