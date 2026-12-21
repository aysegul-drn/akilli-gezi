import Link from 'next/link';

import { buttonClasses } from '@/components/ui/Button';
import { messages } from '@/i18n/tr';

export default function HomePage() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center gap-4 p-8 text-center">
      <span className="rounded-full bg-leaf/20 px-4 py-1 text-sm font-medium text-forest">
        {messages.home.status}
      </span>
      <h1 className="text-4xl font-bold tracking-tight text-forest">{messages.home.title}</h1>
      <p className="max-w-md text-base text-earth">{messages.home.subtitle}</p>
      <nav aria-label="Hesap" className="mt-4 flex flex-wrap justify-center gap-3">
        <Link href="/giris" className={buttonClasses('primary')}>
          {messages.home.loginCta}
        </Link>
        <Link href="/kayit" className={buttonClasses('secondary')}>
          {messages.home.registerCta}
        </Link>
        <Link href="/hesap" className={buttonClasses('secondary')}>
          {messages.home.accountCta}
        </Link>
        <Link href="/rota" className={buttonClasses('secondary')}>
          {messages.home.routeCta}
        </Link>
      </nav>
    </main>
  );
}
