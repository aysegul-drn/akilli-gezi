import { messages } from '@/i18n/tr';
import type { AudioGuideStatus } from '@/lib/api/audioGuides';

const copy = messages.audioGuide;

interface AudioGuideStatusBadgeProps {
  status: AudioGuideStatus;
  durationSeconds?: number | null;
}

const badgeStyles: Record<AudioGuideStatus, string> = {
  pending: 'bg-earth/15 text-earth border-earth/30',
  processing: 'bg-forest/10 text-forest border-forest/30',
  done: 'bg-leaf/20 text-forest border-leaf/40',
  failed: 'bg-earth/20 text-earth border-earth/50',
};

/** Sesli rehber üretim durumu rozeti ve ilerleme göstergesi (WCAG AA kontrast). */
export function AudioGuideStatusBadge({
  status,
  durationSeconds,
}: AudioGuideStatusBadgeProps) {
  const isActive = status === 'pending' || status === 'processing';
  return (
    <span
      role="status"
      aria-live="polite"
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium ${badgeStyles[status]}`}
    >
      {isActive && (
        <span
          aria-hidden="true"
          className="h-2 w-2 animate-pulse rounded-full bg-forest"
        />
      )}
      <span>{copy.statuses[status]}</span>
      {status === 'done' && durationSeconds != null && (
        <span className="text-forest/80">· {copy.duration(durationSeconds)}</span>
      )}
    </span>
  );
}
