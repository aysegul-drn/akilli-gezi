import { messages } from '@/i18n/tr';
import type { RoutePoint } from '@/lib/route/points';

const copy = messages.route.points;

interface PointListProps {
  points: RoutePoint[];
  labels: string[];
  onRemove: (id: number) => void;
}

function formatCoordinate(point: RoutePoint): string {
  return `${point.lat.toFixed(5)}, ${point.lng.toFixed(5)}`;
}

/** Seçilen noktaların sıralı listesi. Her nokta klavyeyle kaldırılabilir. */
export function PointList({ points, labels, onRemove }: PointListProps) {
  if (points.length === 0) {
    return <p className="text-sm text-earth">{copy.empty}</p>;
  }

  return (
    <ol className="flex flex-col gap-2">
      {points.map((point, index) => {
        const label = labels[index] ?? '';
        return (
          <li
            key={point.id}
            className="flex items-center justify-between gap-3 rounded-lg bg-cream px-3 py-2"
          >
            <div className="flex min-w-0 flex-col">
              <span className="text-sm font-semibold text-forest">{label}</span>
              <span className="text-xs text-earth">{formatCoordinate(point)}</span>
            </div>
            <button
              type="button"
              onClick={() => onRemove(point.id)}
              aria-label={copy.remove(label)}
              className="inline-flex min-h-11 min-w-11 shrink-0 items-center justify-center rounded-lg text-earth transition-colors hover:bg-forest/5 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-leaf"
            >
              <svg
                aria-hidden="true"
                viewBox="0 0 24 24"
                className="h-5 w-5"
                fill="none"
                stroke="currentColor"
                strokeWidth={2}
                strokeLinecap="round"
              >
                <path d="M6 6l12 12M18 6L6 18" />
              </svg>
            </button>
          </li>
        );
      })}
    </ol>
  );
}
