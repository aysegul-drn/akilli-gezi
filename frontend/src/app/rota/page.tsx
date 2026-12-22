import type { Metadata } from 'next';

import { RoutePlanner } from '@/components/route/RoutePlanner';
import { messages } from '@/i18n/tr';

export const metadata: Metadata = {
  title: messages.route.title,
};

export default function RoutePage() {
  return (
    <main className="flex min-h-screen flex-col gap-6 p-4 sm:p-8">
      <header className="flex flex-col gap-2">
        <h1 className="text-3xl font-bold tracking-tight text-forest">{messages.route.title}</h1>
        <p className="max-w-2xl text-base text-earth">{messages.route.description}</p>
      </header>
      <RoutePlanner />
    </main>
  );
}
