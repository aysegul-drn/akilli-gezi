'use client';

import dynamic from 'next/dynamic';
import { useMemo, useRef, useState } from 'react';

import { Button } from '@/components/ui/Button';
import { messages } from '@/i18n/tr';
import { getErrorMessage } from '@/lib/api/errors';
import type { CorridorPoi } from '@/lib/api/pois';
import { planRoute, type PlannedRoute, type SavedRoute } from '@/lib/api/routes';
import {
  isSameLocation,
  MAX_ROUTE_POINTS,
  MIN_ROUTE_POINTS,
  pointRole,
  type LatLng,
  type RoutePoint,
} from '@/lib/route/points';

import { CorridorPanel } from './CorridorPanel';
import { PointList } from './PointList';
import { RouteSaveForm } from './RouteSaveForm';
import { useCorridorPois } from './useCorridorPois';

const copy = messages.route;

// Harita için sabit boş dizi: her render'da yeni dizi, POI katmanını gereksiz yeniden çizerdi.
const NO_POIS: CorridorPoi[] = [];

function MapPlaceholder() {
  return (
    <div
      aria-busy="true"
      aria-live="polite"
      className="flex h-80 w-full animate-pulse items-center justify-center rounded-2xl bg-forest/10 sm:h-[30rem]"
    >
      <span className="text-sm text-earth">{copy.mapLoading}</span>
    </div>
  );
}

// Leaflet ağır bir bağımlılıktır; yalnızca istemcide, ilk ihtiyaçta yüklenir.
const RouteMap = dynamic(() => import('./RouteMap'), {
  ssr: false,
  loading: () => <MapPlaceholder />,
});

function labelFor(index: number, total: number): string {
  const role = pointRole(index, total);
  if (role === 'start') return copy.points.start;
  if (role === 'end') return copy.points.end;
  return copy.points.stop(index);
}

function RouteSummary({ plan }: { plan: PlannedRoute }) {
  const kilometers = (plan.distance_m / 1000).toLocaleString('tr-TR', {
    minimumFractionDigits: 1,
    maximumFractionDigits: 1,
  });
  const minutes = Math.max(1, Math.round(plan.duration_s / 60));

  return (
    <div role="status" className="flex flex-col gap-1 rounded-lg bg-cream px-4 py-3">
      <h3 className="text-sm font-semibold text-forest">{copy.result.heading}</h3>
      <p className="text-sm text-forest">{copy.result.distance(kilometers)}</p>
      <p className="text-sm text-forest">{copy.result.duration(minutes)}</p>
    </div>
  );
}

export function RoutePlanner() {
  const [points, setPoints] = useState<RoutePoint[]>([]);
  const [plan, setPlan] = useState<PlannedRoute | null>(null);
  const [planning, setPlanning] = useState(false);
  const [planError, setPlanError] = useState<string | null>(null);
  const [saved, setSaved] = useState<SavedRoute | null>(null);
  const corridor = useCorridorPois(saved?.id ?? null);
  const corridorPois = corridor.view.status === 'ready' ? corridor.view.page.items : NO_POIS;
  // Her değişiklikte artar; eski bir rota isteğinin geç gelen yanıtı yok sayılır.
  const planToken = useRef(0);
  const nextPointId = useRef(1);
  const viewCenter = useRef<LatLng | null>(null);

  const labels = useMemo(() => points.map((_, index) => labelFor(index, points.length)), [points]);
  const atLimit = points.length >= MAX_ROUTE_POINTS;
  const canPlan = points.length >= MIN_ROUTE_POINTS && !planning;

  // Nokta değişince önceki rota sonucu geçersizdir.
  const invalidateResult = () => {
    planToken.current += 1;
    setPlan(null);
    setPlanning(false);
    setPlanError(null);
    setSaved(null);
  };

  const addPoint = (point: LatLng) => {
    const last = points[points.length - 1];
    if (atLimit || (last && isSameLocation(last, point))) return;
    nextPointId.current += 1;
    setPoints([...points, { id: nextPointId.current, ...point }]);
    invalidateResult();
  };

  const removePoint = (id: number) => {
    setPoints(points.filter((point) => point.id !== id));
    invalidateResult();
  };

  const addViewCenter = () => {
    if (viewCenter.current) addPoint(viewCenter.current);
  };

  const handlePlan = async () => {
    const token = planToken.current;
    setPlanError(null);
    setSaved(null);
    setPlanning(true);
    try {
      const result = await planRoute(points);
      if (token !== planToken.current) return;
      setPlan(result);
    } catch (error) {
      if (token !== planToken.current) return;
      setPlan(null);
      setPlanError(getErrorMessage(error));
    } finally {
      if (token === planToken.current) setPlanning(false);
    }
  };

  const stops = points.map((point, index) => ({
    lat: point.lat,
    lng: point.lng,
    name: labels[index] ?? '',
  }));

  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_22rem]">
      <div className="flex flex-col gap-4">
        <RouteMap
          points={points}
          labels={labels}
          path={plan?.path ?? null}
          pois={corridorPois}
          onAddPoint={addPoint}
          onViewChange={(center) => {
            viewCenter.current = center;
          }}
        />
        <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
          <Button variant="secondary" onClick={addViewCenter} disabled={atLimit}>
            {copy.addCenter}
          </Button>
          {atLimit ? <p className="text-sm text-earth">{copy.points.limit}</p> : null}
        </div>
      </div>

      <aside
        aria-label={copy.title}
        className="flex flex-col gap-6 rounded-2xl bg-white p-5 shadow-sm ring-1 ring-forest/10"
      >
        <section aria-labelledby="route-points-heading" className="flex flex-col gap-3">
          <h2 id="route-points-heading" className="text-base font-semibold text-forest">
            {copy.points.heading}
          </h2>
          <PointList points={points} labels={labels} onRemove={removePoint} />
        </section>

        <section aria-label={copy.plan.submit} className="flex flex-col gap-3">
          {points.length < MIN_ROUTE_POINTS ? (
            <p className="text-sm text-earth">{copy.plan.hint}</p>
          ) : null}
          {planError ? (
            <p role="alert" className="text-sm font-medium text-earth">
              {planError}
            </p>
          ) : null}
          <Button onClick={handlePlan} disabled={!canPlan} loading={planning} className="w-full">
            {planning ? copy.plan.submitting : copy.plan.submit}
          </Button>
          {plan ? <RouteSummary plan={plan} /> : null}
        </section>

        {plan ? (
          <section aria-labelledby="route-save-heading" className="flex flex-col gap-3">
            <h2 id="route-save-heading" className="text-base font-semibold text-forest">
              {copy.save.heading}
            </h2>
            {saved ? (
              <p role="status" className="text-sm font-medium text-forest">
                {copy.save.saved(saved.name)}
              </p>
            ) : null}
            <RouteSaveForm stops={stops} onSaved={(route) => setSaved(route)} />
          </section>
        ) : null}

        {saved ? (
          <section aria-labelledby="route-corridor-heading" className="flex flex-col gap-3">
            <h2 id="route-corridor-heading" className="text-base font-semibold text-forest">
              {copy.corridor.heading}
            </h2>
            <p className="text-sm text-earth">{copy.corridor.description}</p>
            <CorridorPanel
              filters={corridor.filters}
              onFiltersChange={corridor.setFilters}
              view={corridor.view}
              onRetry={corridor.retry}
            />
          </section>
        ) : null}
      </aside>
    </div>
  );
}
