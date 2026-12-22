import { API_BASE_URL } from '@/lib/config';

const CSRF_COOKIE_NAME = 'csrf_token';
const CSRF_HEADER_NAME = 'X-CSRF-Token';
const REQUEST_TIMEOUT_MS = 10_000;
const SAFE_METHODS = new Set(['GET', 'HEAD']);

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;

  constructor(status: number, code: string) {
    super(code);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
  }
}

export type HttpMethod = 'GET' | 'POST';

interface RequestOptions {
  method?: HttpMethod;
  body?: unknown;
}

// Çerezler HttpOnly değildir (yalnızca csrf_token); oturum çerezi (access_token) okunamaz.
function readCookie(name: string): string | null {
  if (typeof document === 'undefined') return null;
  for (const part of document.cookie.split(';')) {
    const [key, ...rest] = part.trim().split('=');
    if (key === name) return decodeURIComponent(rest.join('='));
  }
  return null;
}

async function ensureCsrfToken(): Promise<string> {
  const existing = readCookie(CSRF_COOKIE_NAME);
  if (existing) return existing;
  // Sunucu CSRF çerezini ayarlar; bu uç GET olduğu için CSRF başlığı gerektirmez.
  await apiRequest('/api/v1/auth/csrf');
  const fresh = readCookie(CSRF_COOKIE_NAME);
  if (!fresh) throw new ApiError(0, 'csrf_failed');
  return fresh;
}

function extractErrorCode(payload: unknown): string {
  if (typeof payload !== 'object' || payload === null || !('error' in payload)) {
    return 'generic';
  }
  const error = payload.error;
  if (typeof error === 'object' && error !== null && 'code' in error) {
    return typeof error.code === 'string' ? error.code : 'generic';
  }
  return 'generic';
}

/**
 * API çağrısı. Yanıt gövdesi `unknown` döner; çağıran taraf şema ile doğrular.
 * Durum değiştiren istekler (POST) CSRF başlığını otomatik ekler.
 */
export async function apiRequest(path: string, options: RequestOptions = {}): Promise<unknown> {
  const method = options.method ?? 'GET';
  const headers: Record<string, string> = {};
  if (options.body !== undefined) headers['Content-Type'] = 'application/json';
  if (!SAFE_METHODS.has(method)) {
    headers[CSRF_HEADER_NAME] = await ensureCsrfToken();
  }

  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method,
      headers,
      credentials: 'include',
      cache: 'no-store',
      body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
      signal: AbortSignal.timeout(REQUEST_TIMEOUT_MS),
    });
  } catch {
    throw new ApiError(0, 'network_error');
  }

  if (response.status === 204) return null;

  const payload: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    throw new ApiError(response.status, extractErrorCode(payload));
  }
  return payload;
}
