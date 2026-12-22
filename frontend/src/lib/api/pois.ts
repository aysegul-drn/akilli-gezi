import { z } from 'zod';

import { POI_CATEGORIES, type CorridorFilters } from '@/lib/poi/corridor';

import { apiRequest } from './client';

// Sunucu yanıt şeması: beklenmeyen biçim doğrulama hatası verir (sessiz kabul yok).
const coordinateSchema = z.object({
  lat: z.number(),
  lng: z.number(),
});

const corridorPoiSchema = z.object({
  id: z.number(),
  category: z.enum(POI_CATEGORIES),
  location: coordinateSchema,
  locale: z.string(),
  name: z.string(),
  description: z.string().nullable(),
  distance_m: z.number(),
  position: z.number(),
});

const corridorPageSchema = z.object({
  items: z.array(corridorPoiSchema),
  limit: z.number(),
  offset: z.number(),
  has_more: z.boolean(),
});

export type CorridorPoi = z.infer<typeof corridorPoiSchema>;
export type CorridorPoiPage = z.infer<typeof corridorPageSchema>;

/**
 * Kaydedilmiş rotanın koridor POI'leri. Tüm kategoriler seçiliyse `categories` gönderilmez
 * (sunucuda "tümü" anlamına gelir; önbellek anahtarı da tek olur).
 */
export async function fetchCorridorPois(
  routeId: number,
  filters: CorridorFilters,
): Promise<CorridorPoiPage> {
  const params = new URLSearchParams({
    distance_m: String(filters.distanceM),
    locale: 'tr',
  });
  if (filters.categories.length < POI_CATEGORIES.length) {
    for (const category of filters.categories) params.append('categories', category);
  }
  const data = await apiRequest(`/api/v1/routes/${routeId}/corridor-pois?${params.toString()}`);
  return corridorPageSchema.parse(data);
}
