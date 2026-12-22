import L from 'leaflet';

import type { PoiCategory } from '@/lib/poi/corridor';
import type { PointRole } from '@/lib/route/points';

// Tüm işaretçiler tek stil ailesindedir: aynı boyut, aynı kenarlık, marka token'ları.
const MARKER_SIZE = 36;
const POI_MARKER_SIZE = 28;

const ROLE_CLASSES: Record<PointRole, string> = {
  start: 'bg-forest text-cream',
  stop: 'bg-leaf text-forest',
  end: 'bg-earth text-cream',
};

// Koridor POI simgeleri: aynı çizgi kalınlığı ve köşe stili (24x24, sabit yollar).
const POI_ICON_PATHS: Record<PoiCategory, string> = {
  cafe: 'M4 9h12v5a5 5 0 0 1-5 5H9a5 5 0 0 1-5-5V9Zm12 1h1.5a2.5 2.5 0 0 1 0 5H16',
  restaurant: 'M7 3v7m-2-7v4a2 2 0 0 0 4 0V3M7 10v11M17 21V3c-2 1-3 3-3 6h3',
  historic_site: 'M3 21h18M5 21V10m4 11V10m4 11V10m4 11V10M3 10l9-6 9 6',
  hotel: 'M3 19V6M3 15h18v4M21 15v-2a3 3 0 0 0-3-3h-6v5',
  camp_site: 'M2 20 12 4l10 16ZM12 20v-5',
  water_source: 'M12 3c3 4 6 7 6 11a6 6 0 0 1-12 0c0-4 3-7 6-11Z',
  rest_area: 'M4 11h16M6 11v5m12-5v5M4 16h16',
};

const HTML_ESCAPES: Record<string, string> = {
  '&': '&amp;',
  '<': '&lt;',
  '>': '&gt;',
  '"': '&quot;',
  "'": '&#39;',
};

function escapeHtml(value: string): string {
  return value.replace(/[&<>"']/g, (character) => HTML_ESCAPES[character] ?? character);
}

/**
 * Numaralı, rol renkli nokta işaretçisi. Etiket ekran okuyucular için `aria-label` olarak verilir.
 * `className` verildiğinde Leaflet'in varsayılan beyaz kutusu kullanılmaz.
 */
export function createPointIcon(role: PointRole, number: number, label: string): L.DivIcon {
  return L.divIcon({
    className: 'route-marker',
    html:
      `<span role="img" aria-label="${escapeHtml(label)}" ` +
      `class="flex h-9 w-9 items-center justify-center rounded-full border-2 border-cream text-sm font-bold shadow-md ${ROLE_CLASSES[role]}">` +
      `${number}</span>`,
    iconSize: [MARKER_SIZE, MARKER_SIZE],
    iconAnchor: [MARKER_SIZE / 2, MARKER_SIZE / 2],
  });
}

/**
 * Koridor POI işaretçisi: kategori simgesi, krem zemin. Yalnızca görsel katmandır; ayrıntıya
 * erişim listede (klavyeyle) sağlanır, bu yüzden işaretçi etkileşimsizdir.
 */
export function createPoiIcon(category: PoiCategory, label: string): L.DivIcon {
  const half = POI_MARKER_SIZE / 2;
  return L.divIcon({
    className: 'route-marker',
    html:
      `<span role="img" aria-label="${escapeHtml(label)}" ` +
      'class="flex h-7 w-7 items-center justify-center rounded-full border border-forest bg-cream text-forest shadow-sm">' +
      '<svg aria-hidden="true" viewBox="0 0 24 24" class="h-4 w-4" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' +
      `<path d="${POI_ICON_PATHS[category]}"/></svg></span>`,
    iconSize: [POI_MARKER_SIZE, POI_MARKER_SIZE],
    iconAnchor: [half, half],
  });
}
