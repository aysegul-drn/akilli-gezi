'use client';

import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useEffect, useState } from 'react';

import { Button, buttonClasses } from '@/components/ui/Button';
import { fetchCurrentUser, logoutUser, type User } from '@/lib/api/auth';
import { ApiError } from '@/lib/api/client';
import { getErrorMessage } from '@/lib/api/errors';
import { messages } from '@/i18n/tr';

const copy = messages.auth.account;

type LoadState =
  | { status: 'loading' }
  | { status: 'ready'; user: User }
  | { status: 'unauthenticated' }
  | { status: 'error'; message: string };

function AccountSkeleton() {
  return (
    <div className="flex animate-pulse flex-col gap-4" aria-busy="true" aria-live="polite">
      <span className="sr-only">{copy.loading}</span>
      <div className="h-4 w-1/3 rounded bg-forest/10" />
      <div className="h-6 w-2/3 rounded bg-forest/10" />
      <div className="h-4 w-1/4 rounded bg-forest/10" />
      <div className="h-6 w-1/2 rounded bg-forest/10" />
    </div>
  );
}

export function AccountPanel() {
  const router = useRouter();
  const [attempt, setAttempt] = useState(0);
  const [state, setState] = useState<LoadState>({ status: 'loading' });
  const [logoutError, setLogoutError] = useState<string | null>(null);
  const [loggingOut, setLoggingOut] = useState(false);

  useEffect(() => {
    let active = true;
    fetchCurrentUser()
      .then((user) => {
        if (active) setState({ status: 'ready', user });
      })
      .catch((error: unknown) => {
        if (!active) return;
        if (error instanceof ApiError && error.code === 'not_authenticated') {
          setState({ status: 'unauthenticated' });
          return;
        }
        setState({ status: 'error', message: getErrorMessage(error) });
      });
    return () => {
      active = false;
    };
  }, [attempt]);

  const handleLogout = async () => {
    setLogoutError(null);
    setLoggingOut(true);
    try {
      await logoutUser();
      router.replace('/giris');
      router.refresh();
    } catch (error) {
      setLoggingOut(false);
      setLogoutError(getErrorMessage(error));
    }
  };

  if (state.status === 'loading') return <AccountSkeleton />;

  if (state.status === 'unauthenticated') {
    return (
      <div className="flex flex-col gap-4">
        <p className="text-sm text-earth">{copy.loginPrompt}</p>
        <Link href="/giris" className={buttonClasses('primary', 'w-full')}>
          {copy.loginLink}
        </Link>
      </div>
    );
  }

  if (state.status === 'error') {
    return (
      <div className="flex flex-col gap-4">
        <p role="alert" className="text-sm font-medium text-earth">
          {state.message}
        </p>
        <Button variant="secondary" onClick={() => setAttempt((count) => count + 1)}>
          {messages.common.retry}
        </Button>
      </div>
    );
  }

  const { user } = state;
  return (
    <div className="flex flex-col gap-6">
      <dl className="flex flex-col gap-4">
        <div className="flex flex-col gap-1">
          <dt className="text-sm text-earth">{copy.displayNameLabel}</dt>
          <dd className="text-lg font-semibold text-forest">{user.display_name}</dd>
        </div>
        <div className="flex flex-col gap-1">
          <dt className="text-sm text-earth">{copy.emailLabel}</dt>
          <dd className="break-all text-lg font-semibold text-forest">{user.email}</dd>
        </div>
      </dl>

      {logoutError ? (
        <p role="alert" className="text-sm font-medium text-earth">
          {logoutError}
        </p>
      ) : null}

      <Button variant="secondary" loading={loggingOut} onClick={handleLogout} className="w-full">
        {loggingOut ? copy.loggingOut : copy.logout}
      </Button>
    </div>
  );
}
