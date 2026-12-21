import type { Metadata } from 'next';

import { AccountPanel } from '@/components/auth/AccountPanel';
import { Card } from '@/components/ui/Card';
import { messages } from '@/i18n/tr';

export const metadata: Metadata = {
  title: messages.auth.account.title,
};

export default function AccountPage() {
  return (
    <main className="flex min-h-screen items-center justify-center p-4 sm:p-8">
      <Card title={messages.auth.account.title}>
        <AccountPanel />
      </Card>
    </main>
  );
}
