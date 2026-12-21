import { z } from 'zod';

import { messages } from '@/i18n/tr';

// Kurallar backend (app/schemas/route.py) ile aynıdır; sunucu her zaman yeniden doğrular.
export const ROUTE_NAME_MAX_LENGTH = 200;

const { validation } = messages;

export const routeNameSchema = z.object({
  name: z
    .string()
    .trim()
    .min(1, validation.routeNameRequired)
    .max(ROUTE_NAME_MAX_LENGTH, validation.routeNameTooLong),
});

export type RouteNameFormValues = z.infer<typeof routeNameSchema>;
