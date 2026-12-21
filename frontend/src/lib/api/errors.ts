import { messages } from '@/i18n/tr';

import { ApiError } from './client';

type ErrorCode = keyof typeof messages.errors;

function isKnownErrorCode(code: string): code is ErrorCode {
  return Object.prototype.hasOwnProperty.call(messages.errors, code);
}

/** Hatayı kullanıcıya gösterilecek Türkçe metne çevirir. Teknik ayrıntı döndürülmez. */
export function getErrorMessage(error: unknown): string {
  if (error instanceof ApiError && isKnownErrorCode(error.code)) {
    return messages.errors[error.code];
  }
  return messages.errors.generic;
}
