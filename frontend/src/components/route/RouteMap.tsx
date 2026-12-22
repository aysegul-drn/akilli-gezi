'use client';

// Leaflet yalnızca tarayıcıda yüklenir (RoutePlanner, bu bileşeni ssr: false ile dinamik import eder).
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { useEffect, useRef } from 'react';

import { messages } from '@/i18n/tr';
import type { CorridorPoi } from '@/lib/api/pois';
import { MAP_TILE_URL } from '@/lib/config';
import { pointRole, type LatLng, type RoutePoint } from '@/lib/route/points';

import { createPoiIcon, createPointIcon } from './mapIcons';

const copy = messages.route;

// Varsayılan görünüm: Tarihi Yarımada (Sultanahmet – Galata).
const DEFAULT_CENTER: L.LatLngTuple = [41.0086, 28.9802];
const DEFAULT_ZOOM = 14;
const FIT_PADDING: L.PointTuple = [32, 32];

interface RouteMapProps {
  points: RoutePoint[];
  labels: string[];
  path: LatLng[] | null;
  pois: CorridorPoi[];
  onAddPoint: (point: LatLng) => void;
  onViewChange: (center: LatLng) => void;
}

function toTuple(point: LatLng): L.LatLngTuple {
  return [point.lat, point.lng];
}

export default function RouteMap({
  points,
  labels,
  path,
  pois,
  onAddPoint,
  onViewChange,
}: RouteMapProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<L.Map | null>(null);
  const markerLayerRef = useRef<L.LayerGroup | null>(null);
  const pathLayerRef = useRef<L.LayerGroup | null>(null);
  const poiLayerRef = useRef<L.LayerGroup | null>(null);
  // Harita olayları her zaman en güncel geri çağrıları kullanır (yeniden kurulum gerektirmez).
  const handlersRef = useRef({ onAddPoint, onViewChange });

  useEffect(() => {
    handlersRef.current = { onAddPoint, onViewChange };
  });

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    // Fare tekerleği yakınlaştırması yalnızca harita odaklanınca açılır; sayfa kaydırılırken
    // imleç haritanın üstünde kalsa bile harita yakınlaşıp uzaklaşmaz.
    const map = L.map(container, {
      center: DEFAULT_CENTER,
      zoom: DEFAULT_ZOOM,
      scrollWheelZoom: false,
    });
    L.tileLayer(MAP_TILE_URL, { maxZoom: 19, attribution: copy.mapAttribution }).addTo(map);
    markerLayerRef.current = L.layerGroup().addTo(map);
    pathLayerRef.current = L.layerGroup().addTo(map);
    poiLayerRef.current = L.layerGroup().addTo(map);

    const enableWheelZoom = () => map.scrollWheelZoom.enable();
    const disableWheelZoom = () => map.scrollWheelZoom.disable();
    container.addEventListener('focusin', enableWheelZoom);
    container.addEventListener('focusout', disableWheelZoom);

    map.on('click', (event: L.LeafletMouseEvent) => {
      handlersRef.current.onAddPoint({ lat: event.latlng.lat, lng: event.latlng.lng });
    });
    map.on('moveend', () => {
      const center = map.getCenter();
      handlersRef.current.onViewChange({ lat: center.lat, lng: center.lng });
    });

    mapRef.current = map;
    const initialCenter = map.getCenter();
    handlersRef.current.onViewChange({ lat: initialCenter.lat, lng: initialCenter.lng });

    return () => {
      container.removeEventListener('focusin', enableWheelZoom);
      container.removeEventListener('focusout', disableWheelZoom);
      map.remove();
      mapRef.current = null;
      markerLayerRef.current = null;
      pathLayerRef.current = null;
      poiLayerRef.current = null;
    };
  }, []);

  useEffect(() => {
    const layer = markerLayerRef.current;
    if (!layer) return;
    layer.clearLayers();
    points.forEach((point, index) => {
      const icon = createPointIcon(pointRole(index, points.length), index + 1, labels[index] ?? '');
      L.marker(toTuple(point), { icon }).addTo(layer);
    });
  }, [points, labels]);

  // Yalnızca yeni bir rota geldiğinde görünümü sığdırır (her render'da değil).
  useEffect(() => {
    const layer = pathLayerRef.current;
    const map = mapRef.current;
    if (!layer || !map) return;
    layer.clearLayers();
    if (!path || path.length < 2) return;

    const line = L.polyline(path.map(toTuple), {
      className: 'route-path',
      weight: 5,
      lineJoin: 'round',
    }).addTo(layer);
    map.fitBounds(line.getBounds(), { padding: FIT_PADDING });
  }, [path]);

  // Koridor POI katmanı: işaretçiler etkileşimsizdir; ayrıntı listede klavyeyle erişilir.
  useEffect(() => {
    const layer = poiLayerRef.current;
    if (!layer) return;
    layer.clearLayers();
    pois.forEach((poi) => {
      L.marker(toTuple(poi.location), {
        icon: createPoiIcon(poi.category, poi.name),
        interactive: false,
        keyboard: false,
      }).addTo(layer);
    });
  }, [pois]);

  return (
    <div
      ref={containerRef}
      role="region"
      aria-label={copy.mapLabel}
      className="h-80 w-full overflow-hidden rounded-2xl ring-1 ring-forest/10 sm:h-[30rem]"
    />
  );
}
