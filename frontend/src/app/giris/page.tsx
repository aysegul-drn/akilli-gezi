import type { Metadata } from 'next';

import { LoginForm } from '@/components/auth/LoginForm';
import { Card } from '@/components/ui/Card';
import { messages } from '@/i18n/tr';

export const metadata: Metadata = {
  title: messages.auth.login.title,
};

export default function LoginPage() {
  return (
    <main className="flex min-h-screen items-center justify-center p-4 sm:p-8">
      <Card title={messages.auth.login.title} description={messages.auth.login.description}>
        <LoginForm />
      </Card>
    </main>
  );
}
