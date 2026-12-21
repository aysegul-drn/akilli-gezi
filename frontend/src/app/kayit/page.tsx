import type { Metadata } from 'next';

import { RegisterForm } from '@/components/auth/RegisterForm';
import { Card } from '@/components/ui/Card';
import { messages } from '@/i18n/tr';

export const metadata: Metadata = {
  title: messages.auth.register.title,
};

export default function RegisterPage() {
  return (
    <main className="flex min-h-screen items-center justify-center p-4 sm:p-8">
      <Card title={messages.auth.register.title} description={messages.auth.register.description}>
        <RegisterForm />
      </Card>
    </main>
  );
}
