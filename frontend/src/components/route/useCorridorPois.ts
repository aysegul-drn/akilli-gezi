import { useCallback, useEffect, useState } from 'react';

import { messages } from '@/i18n/tr';
import { getErrorMessage } from '@/lib/api/errors';
import { fetchCorridorPois, type CorridorPoiPage } from '@/lib/api/pois';
import { corridorKey, DEFAULT_CORRIDOR_FILTERS, type CorridorFilters } from '@/lib/poi/corridor';

export type CorridorView =
  | { status: 'idle' }
  | { status: 'loading' }
  | { status: 'no-category' }
  | { status: 'error'; message: string }
  | { status: 'ready'; page: CorridorPoiPage };

interface CorridorResult {
  key: string;
  page: CorridorPoiPage | null;
  message: string;
}

/**
 * Koridor POI'lerini filtrelerle birlikte yükler.
 * Eski bir isteğin geç gelen yanıtı yok sayılır; filtre değişince önceki sonuç "yükleniyor"a döner.
 */
export function useCorridorPois(routeId: number | null) {
  const [filters, setFilters] = useState<CorridorFilters>(DEFAULT_CORRIDOR_FILTERS);
  const [attempt, setAttempt] = useState(0);
  const [result, setResult] = useState<CorridorResult | null>(null);

  const hasCategories = filters.categories.length > 0;

  useEffect(() => {
    if (routeId === null || !hasCategories) return;
    const key = corridorKey(routeId, filters, attempt);
    let active = true;
    fetchCorridorPois(routeId, filters)
      .then((page) => {
        if (active) setResult({ key, page, message: '' });
      })
      .catch((error: unknown) => {
        if (active) setResult({ key, page: null, message: getErrorMessage(error) });
      });
    return () => {
      active = false;
    };
  }, [routeId, filters, hasCategories, attempt]);

  const retry = useCallback(() => setAttempt((value) => value + 1), []);

  let view: CorridorView;
  if (routeId === null) {
    view = { status: 'idle' };
  } else if (!hasCategories) {
    view = { status: 'no-category' };
  } else if (result?.key !== corridorKey(routeId, filters, attempt)) {
    view = { status: 'loading' };
  } else if (result.page !== null) {
    view = { status: 'ready', page: result.page };
  } else {
    view = { status: 'error', message: result.message || messages.errors.generic };
  }

  return { filters, setFilters, view, retry };
}
