import { z } from 'zod';

import { apiRequest } from './client';

// Sunucu yanıt şeması: beklenmeyen alan gelirse doğrulama hatası verir (sessiz kabul yok).
export const userSchema = z.object({
  id: z.number(),
  email: z.string(),
  display_name: z.string(),
  created_at: z.string(),
});

export type User = z.infer<typeof userSchema>;

export interface RegisterPayload {
  displayName: string;
  email: string;
  password: string;
  phone: string;
}

export interface LoginPayload {
  email: string;
  password: string;
}

export async function registerUser(payload: RegisterPayload): Promise<User> {
  const data = await apiRequest('/api/v1/auth/register', {
    method: 'POST',
    body: {
      display_name: payload.displayName,
      email: payload.email,
      password: payload.password,
      phone_number: payload.phone,
    },
  });
  return userSchema.parse(data);
}

export async function loginUser(payload: LoginPayload): Promise<User> {
  const data = await apiRequest('/api/v1/auth/login', { method: 'POST', body: payload });
  return userSchema.parse(data);
}

export async function logoutUser(): Promise<void> {
  await apiRequest('/api/v1/auth/logout', { method: 'POST' });
}

export async function fetchCurrentUser(): Promise<User> {
  const data = await apiRequest('/api/v1/auth/me');
  return userSchema.parse(data);
}
