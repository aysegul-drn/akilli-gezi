import { PoiCard } from '@/components/poi/PoiCard';
import { Button } from '@/components/ui/Button';
import { messages } from '@/i18n/tr';
import type { CorridorFilters } from '@/lib/poi/corridor';

import { PoiFilterPanel } from './PoiFilterPanel';
import type { CorridorView } from './useCorridorPois';

const copy = messages.route.corridor;

interface CorridorPanelProps {
  filters: CorridorFilters;
  onFiltersChange: (filters: CorridorFilters) => void;
  view: CorridorView;
  onRetry: () => void;
}

const SKELETON_ROWS = [0, 1, 2] as const;

function LoadingSkeleton() {
  return (
    <div role="status" aria-busy="true" className="flex flex-col gap-2">
      <span className="sr-only">{copy.loading}</span>
      {SKELETON_ROWS.map((row) => (
        <div key={row} aria-hidden="true" className="h-12 animate-pulse rounded-lg bg-forest/10" />
      ))}
    </div>
  );
}

function CorridorResults({ view, onRetry }: Pick<CorridorPanelProps, 'view' | 'onRetry'>) {
  if (view.status === 'idle') return null;
  if (view.status === 'loading') return <LoadingSkeleton />;
  if (view.status === 'no-category') {
    return <p className="text-sm text-earth">{copy.noCategory}</p>;
  }
  if (view.status === 'error') {
    return (
      <div className="flex flex-col gap-3">
        <p role="alert" className="text-sm font-medium text-earth">
          {view.message}
        </p>
        <Button variant="secondary" onClick={onRetry} className="w-full">
          {messages.common.retry}
        </Button>
      </div>
    );
  }

  const { items, has_more: hasMore } = view.page;
  if (items.length === 0) {
    return <p className="text-sm text-earth">{copy.empty}</p>;
  }
  return (
    <div className="flex flex-col gap-3">
      <p role="status" className="text-sm font-medium text-forest">
        {copy.count(items.length)}
      </p>
      <ol aria-label={copy.heading} className="flex flex-col gap-2">
        {items.map((poi, index) => (
          <PoiCard key={poi.id} poi={poi} index={index} />
        ))}
      </ol>
      {hasMore ? <p className="text-xs text-earth">{copy.limitNote}</p> : null}
    </div>
  );
}

/** Koridor POI paneli: filtreler, rota boyunca sıralı liste ve yükleme/hata/boş durumları. */
export function CorridorPanel({ filters, onFiltersChange, view, onRetry }: CorridorPanelProps) {
  return (
    <div className="flex flex-col gap-4">
      <PoiFilterPanel filters={filters} onChange={onFiltersChange} />
      <CorridorResults view={view} onRetry={onRetry} />
    </div>
  );
}
