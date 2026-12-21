import type { ReactNode } from 'react';

interface CardProps {
  title: string;
  description?: string;
  children: ReactNode;
}

export function Card({ title, description, children }: CardProps) {
  return (
    <section className="w-full max-w-md rounded-2xl bg-white p-6 shadow-sm ring-1 ring-forest/10 sm:p-8">
      <header className="mb-6 flex flex-col gap-2">
        <h1 className="text-2xl font-bold tracking-tight text-forest">{title}</h1>
        {description ? <p className="text-sm text-earth">{description}</p> : null}
      </header>
      {children}
    </section>
  );
}
