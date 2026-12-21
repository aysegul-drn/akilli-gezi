import { z } from 'zod';

import { apiRequest } from './client';
import type { LatLng } from '@/lib/route/points';

// Sunucu yanıt şemaları: beklenmeyen biçim doğrulama hatası verir (sessiz kabul yok).
const coordinateSchema = z.object({
  lat: z.number(),
  lng: z.number(),
});

const planResponseSchema = z.object({
  path: z.array(coordinateSchema),
  distance_m: z.number(),
  duration_s: z.number(),
});

const routeResponseSchema = z.object({
  id: z.number(),
  name: z.string(),
  path: z.array(coordinateSchema),
  stops: z.array(
    z.object({
      sequence: z.number(),
      name: z.string(),
      location: coordinateSchema,
    }),
  ),
});

export type PlannedRoute = z.infer<typeof planResponseSchema>;
export type SavedRoute = z.infer<typeof routeResponseSchema>;

export interface StopPayload extends LatLng {
  name: string;
}

export async function planRoute(points: LatLng[]): Promise<PlannedRoute> {
  const data = await apiRequest('/api/v1/routes/plan', {
    method: 'POST',
    body: { points: points.map(({ lat, lng }) => ({ lat, lng })) },
  });
  return planResponseSchema.parse(data);
}

export async function saveRoute(name: string, stops: StopPayload[]): Promise<SavedRoute> {
  const data = await apiRequest('/api/v1/routes', {
    method: 'POST',
    body: {
      name,
      stops: stops.map(({ lat, lng, name: stopName }) => ({ lat, lng, name: stopName })),
    },
  });
  return routeResponseSchema.parse(data);
}
