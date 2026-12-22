import { Button } from '@/components/ui/Button';
import { messages } from '@/i18n/tr';
import { POI_CATEGORIES, type CorridorFilters, type PoiCategory } from '@/lib/poi/corridor';

const copy = messages.route.corridor;
const poiCopy = messages.poi;

interface PoiFilterPanelProps {
  filters: CorridorFilters;
  onChange: (filters: CorridorFilters) => void;
}

/** Kategori ve mesafe filtreleri. Her değişiklik anında geri bildirim için üst bileşene iletilir. */
export function PoiFilterPanel({ filters, onChange }: PoiFilterPanelProps) {
  const toggleCategory = (category: PoiCategory) => {
    const selected = filters.categories.includes(category)
      ? filters.categories.filter((item) => item !== category)
      : [...filters.categories, category];
    onChange({ ...filters, categories: selected });
  };

  return (
    <div className="flex flex-col gap-4 rounded-lg bg-cream p-3">
      <h3 className="text-sm font-semibold text-forest">{copy.filtersHeading}</h3>

      <fieldset className="flex flex-col gap-2">
        <legend className="text-sm font-medium text-earth">{copy.categoriesLegend}</legend>
        <div className="grid grid-cols-2 gap-x-3">
          {POI_CATEGORIES.map((category) => (
            <label
              key={category}
              className="flex min-h-11 cursor-pointer items-center gap-2 text-sm text-forest"
            >
              <input
                type="checkbox"
                className="h-5 w-5 accent-forest"
                checked={filters.categories.includes(category)}
                onChange={() => toggleCategory(category)}
              />
              {poiCopy.categories[category]}
            </label>
          ))}
        </div>
        <div className="flex flex-wrap gap-2">
          <Button
            variant="secondary"
            onClick={() => onChange({ ...filters, categories: [...POI_CATEGORIES] })}
            disabled={filters.categories.length === POI_CATEGORIES.length}
          >
            {copy.selectAll}
          </Button>
          <Button
            variant="secondary"
            onClick={() => onChange({ ...filters, categories: [] })}
            disabled={filters.categories.length === 0}
          >
            {copy.clearAll}
          </Button>
        </div>
      </fieldset>

      <fieldset className="flex flex-col gap-2">
        <legend className="text-sm font-medium text-earth">{copy.distanceLegend}</legend>
        <div className="flex flex-wrap gap-2">
          {poiCopy.distances.map((option) => (
            <label
              key={option.value}
              className="flex min-h-11 cursor-pointer items-center gap-2 rounded-lg border border-forest/20 bg-white px-3 text-sm text-forest"
            >
              <input
                type="radio"
                name="corridor-distance"
                className="h-5 w-5 accent-forest"
                checked={filters.distanceM === option.value}
                onChange={() => onChange({ ...filters, distanceM: option.value })}
              />
              {option.label}
            </label>
          ))}
        </div>
      </fieldset>
    </div>
  );
}
