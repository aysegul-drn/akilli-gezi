import { messages } from '@/i18n/tr';
import type { CorridorPoi } from '@/lib/api/pois';

const copy = messages.poi;
const routeCopy = messages.route.corridor;

interface PoiCardProps {
  poi: CorridorPoi;
  index: number;
}

/** Rota koridorundaki tek bir yer. Sıra numarası rota boyunca sıralamayı gösterir. */
export function PoiCard({ poi, index }: PoiCardProps) {
  return (
    <li className="flex items-start gap-3 rounded-lg bg-cream px-3 py-2">
      <span
        aria-hidden="true"
        className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-forest text-sm font-bold text-cream"
      >
        {index + 1}
      </span>
      <div className="flex min-w-0 flex-col">
        <span className="text-sm font-semibold text-forest">{poi.name}</span>
        <span className="text-xs text-earth">
          {copy.categories[poi.category]} · {routeCopy.distance(poi.distance_m)}
        </span>
      </div>
    </li>
  );
}
