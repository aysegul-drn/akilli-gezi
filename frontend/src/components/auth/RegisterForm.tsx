'use client';

import { zodResolver } from '@hookform/resolvers/zod';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { useState } from 'react';
import { useForm, useWatch } from 'react-hook-form';

import { PasswordStrength } from '@/components/auth/PasswordStrength';
import { Button } from '@/components/ui/Button';
import { TextField } from '@/components/ui/TextField';
import { messages } from '@/i18n/tr';
import { registerUser } from '@/lib/api/auth';
import { getErrorMessage } from '@/lib/api/errors';
import { normalizePhone, registerSchema, type RegisterFormValues } from '@/lib/validation/auth';

const copy = messages.auth.register;
const fields = messages.auth.fields;

const EMPTY_VALUES: RegisterFormValues = {
  displayName: '',
  email: '',
  phone: '',
  password: '',
  passwordConfirm: '',
};

export function RegisterForm() {
  const router = useRouter();
  const [serverError, setServerError] = useState<string | null>(null);
  const {
    control,
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<RegisterFormValues>({
    resolver: zodResolver(registerSchema),
    defaultValues: EMPTY_VALUES,
    mode: 'onTouched',
  });

  // useWatch, React Compiler ile uyumludur (watch() yerine).
  const password = useWatch({ control, name: 'password', defaultValue: '' });

  const onSubmit = async (values: RegisterFormValues) => {
    setServerError(null);
    try {
      await registerUser({
        displayName: values.displayName,
        email: values.email,
        password: values.password,
        phone: normalizePhone(values.phone),
      });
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
        label={fields.displayName.label}
        autoComplete="name"
        error={errors.displayName?.message}
        {...register('displayName')}
      />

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
        label={fields.phone.label}
        type="tel"
        autoComplete="tel"
        inputMode="tel"
        hint={fields.phone.hint}
        error={errors.phone?.message}
        {...register('phone')}
      />

      <div className="flex flex-col gap-2">
        <TextField
          label={fields.password.label}
          type="password"
          autoComplete="new-password"
          hint={fields.password.hint}
          error={errors.password?.message}
          {...register('password')}
        />
        <PasswordStrength password={password} />
      </div>

      <TextField
        label={fields.passwordConfirm.label}
        type="password"
        autoComplete="new-password"
        error={errors.passwordConfirm?.message}
        {...register('passwordConfirm')}
      />

      <Button type="submit" loading={isSubmitting} className="w-full">
        {isSubmitting ? copy.submitting : copy.submit}
      </Button>

      <p className="text-center text-sm text-earth">
        {copy.haveAccount}{' '}
        <Link href="/giris" className="font-semibold text-forest underline underline-offset-4">
          {copy.loginLink}
        </Link>
      </p>
    </form>
  );
}
