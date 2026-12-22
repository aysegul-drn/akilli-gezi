import { z } from 'zod';

import { apiRequest } from './client';

export const audioGuideStatusSchema = z.enum(['pending', 'processing', 'done', 'failed']);
export type AudioGuideStatus = z.infer<typeof audioGuideStatusSchema>;

export const audioLocaleSchema = z.enum(['tr', 'en']);
export type AudioLocale = z.infer<typeof audioLocaleSchema>;

export const audioGuideSchema = z.object({
  id: z.number().int().positive(),
  poi_id: z.number().int().positive(),
  locale: z.string(),
  status: audioGuideStatusSchema,
  voice: z.string().nullable(),
  provider: z.string().nullable(),
  duration_seconds: z.number().int().nonnegative().nullable(),
  attempts: z.number().int().nonnegative(),
  audio_url: z.string().url().nullable(),
  reused: z.boolean().optional(),
});

export type AudioGuide = z.infer<typeof audioGuideSchema>;

export async function getPoiAudioGuide(poiId: number, locale: AudioLocale): Promise<AudioGuide> {
  const payload = await apiRequest(`/api/v1/pois/${poiId}/audio-guides/${locale}`);
  return audioGuideSchema.parse(payload);
}

export async function requestAudioGuideGeneration(
  poiId: number,
  locale: AudioLocale,
  voice?: string,
): Promise<AudioGuide> {
  const payload = await apiRequest(`/api/v1/pois/${poiId}/audio-guides`, {
    method: 'POST',
    body: voice ? { locale, voice } : { locale },
  });
  return audioGuideSchema.parse(payload);
}
