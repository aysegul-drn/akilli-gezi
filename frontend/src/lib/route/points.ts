// Rota noktası yardımcıları. Sunucu sınırlarıyla aynıdır (bkz. backend app/schemas/route.py).
export const MAX_ROUTE_POINTS = 10;
export const MIN_ROUTE_POINTS = 2;

export interface LatLng {
  lat: number;
  lng: number;
}

/** Haritada seçilen nokta. `id` yalnızca listede anahtar olarak kullanılır. */
export interface RoutePoint extends LatLng {
  id: number;
}

export type PointRole = 'start' | 'stop' | 'end';

/** İlk nokta başlangıç, son nokta bitiş, aradakiler duraktır. Tek nokta başlangıçtır. */
export function pointRole(index: number, total: number): PointRole {
  if (index === 0) return 'start';
  if (index === total - 1) return 'end';
  return 'stop';
}

/** Aynı konuma üst üste eklenen nokta gereksizdir (sunucu da reddeder). */
export function isSameLocation(a: LatLng, b: LatLng): boolean {
  return a.lat === b.lat && a.lng === b.lng;
}
