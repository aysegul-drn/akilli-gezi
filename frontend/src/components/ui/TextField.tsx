import { useId, type InputHTMLAttributes, type Ref } from 'react';

interface TextFieldProps extends InputHTMLAttributes<HTMLInputElement> {
  label: string;
  error?: string;
  hint?: string;
  ref?: Ref<HTMLInputElement>;
}

/**
 * Etiketli metin alanı. Etiket ve hata/ipucu programatik olarak bağlanır (ARIA);
 * hata durumunda `aria-invalid` ayarlanır. Hata metni renkle değil, yazıyla da belirtilir.
 */
export function TextField({ label, error, hint, id, className, ref, ...rest }: TextFieldProps) {
  const generatedId = useId();
  const inputId = id ?? generatedId;
  const hintId = `${inputId}-hint`;
  const errorId = `${inputId}-error`;
  const describedBy = [hint ? hintId : null, error ? errorId : null].filter(Boolean).join(' ');

  const inputClasses = [
    'min-h-11 w-full rounded-lg border bg-white px-3 py-2 text-base text-forest',
    'placeholder:text-earth/60 focus:outline-none focus-visible:ring-2 focus-visible:ring-leaf',
    error ? 'border-earth' : 'border-forest/30 focus:border-leaf',
    className,
  ]
    .filter(Boolean)
    .join(' ');

  return (
    <div className="flex flex-col gap-1.5">
      <label htmlFor={inputId} className="text-sm font-medium text-forest">
        {label}
      </label>
      <input
        ref={ref}
        id={inputId}
        aria-invalid={error ? true : undefined}
        aria-describedby={describedBy || undefined}
        className={inputClasses}
        {...rest}
      />
      {hint && !error ? (
        <p id={hintId} className="text-xs text-earth">
          {hint}
        </p>
      ) : null}
      {error ? (
        <p id={errorId} className="text-sm font-medium text-earth">
          {error}
        </p>
      ) : null}
    </div>
  );
}
