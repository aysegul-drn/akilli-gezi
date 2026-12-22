// Koridor POI sözleşmesi. Değerler sunucu şemasıyla aynıdır (bkz. backend app/models/poi.py).
export const POI_CATEGORIES = [
  'cafe',
  'restaurant',
  'historic_site',
  'hotel',
  'camp_site',
  'water_source',
  'rest_area',
] as const;

export type PoiCategory = (typeof POI_CATEGORIES)[number];

/** Filtre seçenekleri (metre). Değerler API'ye gönderilir; etiketler i18n dosyasındadır. */
export const CORRIDOR_DISTANCES_M = [100, 300, 1000] as const;

export interface CorridorFilters {
  distanceM: number;
  categories: PoiCategory[];
}

export const DEFAULT_CORRIDOR_FILTERS: CorridorFilters = {
  distanceM: 300,
  categories: [...POI_CATEGORIES],
};

/**
 * Önbellek ve yarış koşulu için istek kimliği: rota, mesafe, kategoriler ve deneme sayısı.
 * Kategoriler sıralanır; seçim sırası sonucu değiştirmez.
 */
export function corridorKey(routeId: number, filters: CorridorFilters, attempt: number): string {
  const categories = [...filters.categories].sort().join(',');
  return `${routeId}|${filters.distanceM}|${categories}|${attempt}`;
}
