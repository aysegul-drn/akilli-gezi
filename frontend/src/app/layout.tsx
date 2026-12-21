import type { Metadata, Viewport } from 'next';
import type { ReactNode } from 'react';

import { messages } from '@/i18n/tr';

import './globals.css';

export const metadata: Metadata = {
  title: messages.app.name,
  description: messages.app.description,
};

export const viewport: Viewport = {
  themeColor: '#1b4332',
  width: 'device-width',
  initialScale: 1,
};

interface RootLayoutProps {
  children: ReactNode;
}

export default function RootLayout({ children }: RootLayoutProps) {
  return (
    <html lang="tr">
      <body className="min-h-screen">{children}</body>
    </html>
  );
}
