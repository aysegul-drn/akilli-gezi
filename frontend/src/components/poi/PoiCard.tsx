'use client';

import { useState } from 'react';

import { AudioGuideStatusBadge } from '@/components/poi/AudioGuideStatusBadge';
import { messages } from '@/i18n/tr';
import {
  getPoiAudioGuide,
  requestAudioGuideGeneration,
  type AudioGuide,
  type AudioLocale,
} from '@/lib/api/audioGuides';
import { getErrorMessage } from '@/lib/api/errors';
import type { CorridorPoi } from '@/lib/api/pois';

const copy = messages.poi;
const routeCopy = messages.route.corridor;
const audioCopy = messages.audioGuide;

interface PoiCardProps {
  poi: CorridorPoi;
  index: number;
}

/** Rota koridorundaki tek bir yer. Sıra numarası ve sesli rehber üretim durumu gösterilir. */
export function PoiCard({ poi, index }: PoiCardProps) {
  const [locale, setLocale] = useState<AudioLocale>('tr');
  const [guide, setGuide] = useState<AudioGuide | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleGenerate() {
    setSubmitting(true);
    setError(null);
    try {
      const result = await requestAudioGuideGeneration(poi.id, locale);
      setGuide(result);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  }

  async function handleRefresh() {
    setSubmitting(true);
    setError(null);
    try {
      const result = await getPoiAudioGuide(poi.id, locale);
      setGuide(result);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  }

  const isInProgress = guide?.status === 'pending' || guide?.status === 'processing';

  return (
    <li className="flex flex-col gap-2 rounded-lg bg-cream px-3 py-2.5">
      <div className="flex items-start gap-3">
        <span
          aria-hidden="true"
          className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-forest text-sm font-bold text-cream"
        >
          {index + 1}
        </span>
        <div className="flex min-w-0 flex-1 flex-col">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="text-sm font-semibold text-forest">{poi.name}</span>
            {guide && (
              <AudioGuideStatusBadge
                status={guide.status}
                durationSeconds={guide.duration_seconds}
              />
            )}
          </div>
          <span className="text-xs text-earth">
            {copy.categories[poi.category]} · {routeCopy.distance(poi.distance_m)}
          </span>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-2 pl-10">
        <label className="sr-only" htmlFor={`audio-locale-${poi.id}`}>
          {audioCopy.localeLabel}
        </label>
        <select
          id={`audio-locale-${poi.id}`}
          value={locale}
          onChange={(e) => {
            setLocale(e.target.value as AudioLocale);
            setGuide(null);
            setError(null);
          }}
          className="min-h-[36px] rounded-md border border-forest/20 bg-white px-2 text-xs text-forest focus:border-forest focus:outline-none"
        >
          <option value="tr">{audioCopy.locales.tr}</option>
          <option value="en">{audioCopy.locales.en}</option>
        </select>

        {isInProgress ? (
          <button
            type="button"
            onClick={handleRefresh}
            disabled={submitting}
            className="min-h-[36px] rounded-md border border-forest/30 px-2.5 text-xs font-medium text-forest transition hover:bg-forest/5 disabled:opacity-50"
          >
            {audioCopy.refresh}
          </button>
        ) : (
          <button
            type="button"
            onClick={handleGenerate}
            disabled={submitting}
            className="min-h-[36px] rounded-md bg-forest px-2.5 text-xs font-medium text-cream transition hover:bg-forest/90 disabled:opacity-50"
          >
            {submitting
              ? audioCopy.generating
              : guide?.status === 'failed'
                ? audioCopy.regenerate
                : audioCopy.generate}
          </button>
        )}
      </div>

      {error && (
        <p role="alert" className="pl-10 text-xs text-earth">
          {error}
        </p>
      )}
    </li>
  );
}
