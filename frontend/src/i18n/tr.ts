// Tüm kullanıcıya görünen metinler i18n dosyalarında tutulur (metin gömülmez).
// Çok dilli destek (faz 10 öncesi) için bu yapı yeni dil dosyalarıyla genişletilir.
export const messages = {
  app: {
    name: 'Akıllı Gezi',
    description: 'Yapay zeka destekli sesli rehber ve akıllı rota platformu',
  },
  home: {
    title: 'Akıllı Gezi',
    subtitle: 'Sesli rehber ve akıllı rota platformu yakında burada.',
    status: 'Altyapı hazır',
    loginCta: 'Giriş yap',
    registerCta: 'Hesap oluştur',
    accountCta: 'Hesabım',
  },
  common: {
    loading: 'Yükleniyor…',
    retry: 'Tekrar dene',
  },
  auth: {
    login: {
      title: 'Giriş yap',
      description: 'Hesabınıza e-posta adresiniz ve şifrenizle giriş yapın.',
      submit: 'Giriş yap',
      submitting: 'Giriş yapılıyor…',
      noAccount: 'Hesabınız yok mu?',
      registerLink: 'Hesap oluşturun',
    },
    register: {
      title: 'Hesap oluştur',
      description: 'Rotaları kaydetmek ve sesli rehberlere erişmek için hesap oluşturun.',
      submit: 'Hesap oluştur',
      submitting: 'Hesap oluşturuluyor…',
      haveAccount: 'Zaten hesabınız var mı?',
      loginLink: 'Giriş yapın',
    },
    fields: {
      displayName: {
        label: 'Ad soyad',
      },
      email: {
        label: 'E-posta',
        hint: 'Girişte kullanacağınız adres.',
      },
      phone: {
        label: 'Telefon (isteğe bağlı)',
        hint: 'Ülke koduyla yazın, örn. +90 555 123 45 67',
      },
      password: {
        label: 'Şifre',
        hint: 'En az 8 karakter; harf ve rakam içermeli.',
      },
      passwordConfirm: {
        label: 'Şifre (tekrar)',
      },
    },
    strength: {
      label: 'Şifre gücü',
      levels: ['Çok zayıf', 'Zayıf', 'Orta', 'Güçlü', 'Çok güçlü'] as const,
    },
    account: {
      title: 'Hesabım',
      loading: 'Hesap bilgileriniz yükleniyor…',
      emailLabel: 'E-posta',
      displayNameLabel: 'Ad soyad',
      logout: 'Çıkış yap',
      loggingOut: 'Çıkış yapılıyor…',
      loginPrompt: 'Hesap bilgilerinizi görmek için giriş yapın.',
      loginLink: 'Giriş sayfasına git',
    },
  },
  validation: {
    required: 'Bu alan zorunludur.',
    emailInvalid: 'Geçerli bir e-posta adresi girin.',
    displayNameTooLong: 'Ad en fazla 100 karakter olabilir.',
    passwordMin: 'Şifre en az 8 karakter olmalı.',
    passwordMax: 'Şifre en fazla 128 karakter olabilir.',
    passwordNeedsLetterAndDigit: 'Şifre harf ve rakam içermeli.',
    passwordMismatch: 'Şifreler eşleşmiyor.',
    phoneInvalid: 'Telefonu +90 555 123 45 67 biçiminde (ülke koduyla) girin.',
  },
  // Sunucu hata kodları (bkz. backend app/api/errors.py) ve istemci hataları.
  errors: {
    generic: 'Bir sorun oluştu. Lütfen tekrar deneyin.',
    network_error: 'Sunucuya ulaşılamadı. İnternet bağlantınızı kontrol edip tekrar deneyin.',
    invalid_credentials: 'E-posta adresi veya şifre hatalı.',
    registration_failed:
      'Kayıt tamamlanamadı. Bilgilerinizi kontrol edip tekrar deneyin veya giriş yapın.',
    too_many_attempts:
      'Çok fazla deneme yapıldı. Güvenliğiniz için lütfen bir süre sonra tekrar deneyin.',
    csrf_failed: 'Oturum doğrulanamadı. Sayfayı yenileyip tekrar deneyin.',
    not_authenticated: 'Bu sayfayı görmek için giriş yapmanız gerekiyor.',
    service_unavailable: 'Hizmet geçici olarak kullanılamıyor. Lütfen daha sonra tekrar deneyin.',
    validation_error: 'Girdiğiniz bilgilerde hata var. Lütfen alanları kontrol edin.',
  },
} as const;

export type Messages = typeof messages;
