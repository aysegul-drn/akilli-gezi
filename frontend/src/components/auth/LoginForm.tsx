'use client';

import { zodResolver } from '@hookform/resolvers/zod';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useForm } from 'react-hook-form';
import { useState } from 'react';

import { messages } from '@/i18n/tr';
import { getErrorMessage } from '@/lib/api/errors';
import { loginUser } from '@/lib/api/auth';
import { loginSchema, type LoginFormValues } from '@/lib/validation/auth';
import { Button } from '@/components/ui/Button';
import { TextField } from '@/components/ui/TextField';

const copy = messages.auth.login;
const fields = messages.auth.fields;

export function LoginForm() {
  const router = useRouter();
  const [serverError, setServerError] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: '', password: '' },
    mode: 'onTouched',
  });

  const onSubmit = async (values: LoginFormValues) => {
    setServerError(null);
    try {
      await loginUser(values);
      router.replace('/hesap');
      router.refresh();
    } catch (error) {
      setServerError(getErrorMessage(error));
    }
  };

  return (
    <form className="flex flex-col gap-5" onSubmit={handleSubmit(onSubmit)} noValidate>
      {serverError ? (
        <p
          role="alert"
          className="rounded-lg bg-cream px-4 py-3 text-sm font-medium text-earth ring-1 ring-earth/40"
        >
          {serverError}
        </p>
      ) : null}

      <TextField
        label={fields.email.label}
        type="email"
        autoComplete="email"
        inputMode="email"
        hint={fields.email.hint}
        error={errors.email?.message}
        {...register('email')}
      />

      <TextField
        label={fields.password.label}
        type="password"
        autoComplete="current-password"
        error={errors.password?.message}
        {...register('password')}
      />

      <Button type="submit" loading={isSubmitting} className="w-full">
        {isSubmitting ? copy.submitting : copy.submit}
      </Button>

      <p className="text-center text-sm text-earth">
        {copy.noAccount}{' '}
        <Link href="/kayit" className="font-semibold text-forest underline underline-offset-4">
          {copy.registerLink}
        </Link>
      </p>
    </form>
  );
}
