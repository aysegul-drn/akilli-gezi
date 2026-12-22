import { messages } from '@/i18n/tr';
import { getPasswordStrength, type PasswordStrengthLevel } from '@/lib/validation/password';

const SEGMENTS = [0, 1, 2, 3] as const;

function segmentColor(level: PasswordStrengthLevel): string {
  if (level >= 4) return 'bg-forest';
  if (level >= 2) return 'bg-leaf';
  return 'bg-earth';
}

interface PasswordStrengthProps {
  password: string;
}

export function PasswordStrength({ password }: PasswordStrengthProps) {
  if (password.length === 0) return null;

  const level = getPasswordStrength(password);
  const filled = Math.min(level, SEGMENTS.length);

  return (
    <div className="flex flex-col gap-1.5" aria-live="polite">
      <div className="flex gap-1" aria-hidden="true">
        {SEGMENTS.map((segment) => (
          <span
            key={segment}
            className={`h-1.5 flex-1 rounded-full ${
              segment < filled ? segmentColor(level) : 'bg-forest/10'
            }`}
          />
        ))}
      </div>
      <p className="text-xs text-earth">
        {messages.auth.strength.label}:{' '}
        <span className="font-semibold text-forest">{messages.auth.strength.levels[level]}</span>
      </p>
    </div>
  );
}
