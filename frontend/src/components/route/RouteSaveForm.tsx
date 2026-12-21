'use client';

import { zodResolver } from '@hookform/resolvers/zod';
import Link from 'next/link';
import { useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';

import { Button, buttonClasses } from '@/components/ui/Button';
import { TextField } from '@/components/ui/TextField';
import { fetchCurrentUser } from '@/lib/api/auth';
import { ApiError } from '@/lib/api/client';
import { getErrorMessage } from '@/lib/api/errors';
import { saveRoute, type SavedRoute, type StopPayload } from '@/lib/api/routes';
import { messages } from '@/i18n/tr';
import { routeNameSchema, type RouteNameFormValues } from '@/lib/validation/route';

const copy = messages.route.save;

type AuthState =
  | { status: 'checking' }
  | { status: 'signed-in' }
  | { status: 'signed-out' }
  | { status: 'error'; message: string };

interface RouteSaveFormProps {
  stops: StopPayload[];
  onSaved: (route: SavedRoute) => void;
}

/** Rotayı kaydetme. Kayıt yalnızca giriş yapmış kullanıcıya açıktır; değilse giriş bağlantısı gösterilir. */
export function RouteSaveForm({ stops, onSaved }: RouteSaveFormProps) {
  const [auth, setAuth] = useState<AuthState>({ status: 'checking' });
  const [serverError, setServerError] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<RouteNameFormValues>({
    resolver: zodResolver(routeNameSchema),
    defaultValues: { name: '' },
    mode: 'onTouched',
  });

  useEffect(() => {
    let active = true;
    fetchCurrentUser()
      .then(() => {
        if (active) setAuth({ status: 'signed-in' });
      })
      .catch((error: unknown) => {
        if (!active) return;
        if (error instanceof ApiError && error.code === 'not_authenticated') {
          setAuth({ status: 'signed-out' });
          return;
        }
        setAuth({ status: 'error', message: getErrorMessage(error) });
      });
    return () => {
      active = false;
    };
  }, []);

  const onSubmit = async (values: RouteNameFormValues) => {
    setServerError(null);
    try {
      const route = await saveRoute(values.name, stops);
      reset({ name: '' });
      onSaved(route);
    } catch (error) {
      setServerError(getErrorMessage(error));
    }
  };

  if (auth.status === 'checking') {
    return (
      <p aria-busy="true" aria-live="polite" className="text-sm text-earth">
        {copy.checking}
      </p>
    );
  }

  if (auth.status === 'error') {
    return (
      <p role="alert" className="text-sm font-medium text-earth">
        {auth.message}
      </p>
    );
  }

  if (auth.status === 'signed-out') {
    return (
      <div className="flex flex-col gap-3">
        <p className="text-sm text-earth">{copy.loginPrompt}</p>
        <Link href="/giris" className={buttonClasses('secondary', 'w-full')}>
          {copy.loginLink}
        </Link>
      </div>
    );
  }

  return (
    <form className="flex flex-col gap-4" onSubmit={handleSubmit(onSubmit)} noValidate>
      {serverError ? (
        <p role="alert" className="text-sm font-medium text-earth">
          {serverError}
        </p>
      ) : null}

      <TextField
        label={copy.nameLabel}
        type="text"
        autoComplete="off"
        hint={copy.nameHint}
        error={errors.name?.message}
        {...register('name')}
      />

      <Button type="submit" loading={isSubmitting} className="w-full">
        {isSubmitting ? copy.submitting : copy.submit}
      </Button>
    </form>
  );
}
