import L from 'leaflet';

import type { PointRole } from '@/lib/route/points';

// Tüm işaretçiler tek stil ailesindedir: aynı boyut, aynı kenarlık, marka token'ları.
const MARKER_SIZE = 36;

const ROLE_CLASSES: Record<PointRole, string> = {
  start: 'bg-forest text-cream',
  stop: 'bg-leaf text-forest',
  end: 'bg-earth text-cream',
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
