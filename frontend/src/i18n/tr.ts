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
    routeCta: 'Rota planla',
  },
  route: {
    title: 'Rota planla',
    description:
      'Haritaya tıklayarak başlangıç ve bitiş noktasını seçin; isterseniz aralara durak ekleyin.',
    mapLabel: 'Rota haritası',
    mapLoading: 'Harita yükleniyor…',
    mapAttribution: '© OpenStreetMap katkıcıları',
    addCenter: 'Harita merkezini nokta olarak ekle',
    points: {
      heading: 'Noktalar',
      empty: 'Henüz nokta yok. Haritaya tıklayın ya da harita merkezini ekleyin.',
      limit: 'Bir rotada en fazla 10 nokta olabilir.',
      start: 'Başlangıç',
      stop: (index: number) => `Ara durak ${index}`,
      end: 'Bitiş',
      remove: (label: string) => `${label} noktasını kaldır`,
    },
    plan: {
      submit: 'Rotayı çiz',
      submitting: 'Rota hesaplanıyor…',
      hint: 'Rota çizmek için en az iki nokta seçin.',
    },
    result: {
      heading: 'Rota özeti',
      distance: (km: string) => `${km} km`,
      duration: (minutes: number) => `Yaklaşık ${minutes} dk yürüyüş`,
    },
    save: {
      heading: 'Rotayı kaydet',
      nameLabel: 'Rota adı',
      nameHint: 'Kaydedilen rotalara hesabınızdan erişebilirsiniz.',
      submit: 'Rotayı kaydet',
      submitting: 'Kaydediliyor…',
      saved: (name: string) => `“${name}” rotası kaydedildi.`,
      checking: 'Oturum kontrol ediliyor…',
      loginPrompt: 'Rotayı kaydetmek için giriş yapmanız gerekiyor.',
      loginLink: 'Giriş yap',
    },
    corridor: {
      heading: 'Rota koridorundaki yerler',
      description:
        'Kaydettiğiniz rotanın yakınındaki kafe, restoran ve ilgi noktaları rota boyunca sıralanır.',
      filtersHeading: 'Filtreler',
      categoriesLegend: 'Kategoriler',
      selectAll: 'Tümünü seç',
      clearAll: 'Temizle',
      distanceLegend: 'Rotaya uzaklık',
      loading: 'Yerler yükleniyor…',
      count: (n: number) => `${n} yer bulundu`,
      empty: 'Bu filtrelerle rota koridorunda yer bulunamadı. Mesafeyi artırmayı deneyin.',
      noCategory: 'Yerleri listelemek için en az bir kategori seçin.',
      limitNote:
        'Yalnızca ilk sonuçlar gösteriliyor. Mesafeyi azaltarak listeyi daraltabilirsiniz.',
      distance: (meters: number) => `${Math.round(meters)} m`,
    },
  },
  poi: {
    categories: {
      cafe: 'Kafe',
      restaurant: 'Restoran',
      historic_site: 'Tarihi alan',
      hotel: 'Otel',
      camp_site: 'Kamp alanı',
      water_source: 'Su kaynağı',
      rest_area: 'Dinlenme alanı',
    },
    distances: [
      { value: 100, label: '100 m' },
      { value: 300, label: '300 m' },
      { value: 1000, label: '1 km' },
    ],
  },
  audioGuide: {
    generate: 'Sesli rehber oluştur',
    regenerate: 'Tekrar dene',
    refresh: 'Durumu yenile',
    generating: 'Kuyruğa alınıyor…',
    localeLabel: 'Anlatım dili',
    locales: {
      tr: 'Türkçe',
      en: 'English',
    },
    statuses: {
      pending: 'Sırada',
      processing: 'Üretiliyor…',
      done: 'Hazır',
      failed: 'Başarısız',
    },
    duration: (seconds: number) => `${seconds} sn`,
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
    routeNameRequired: 'Rota adı zorunludur.',
    routeNameTooLong: 'Rota adı en fazla 200 karakter olabilir.',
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
    not_found: 'Rota bulunamadı. Rotayı yeniden kaydedip tekrar deneyin.',
    service_unavailable: 'Hizmet geçici olarak kullanılamıyor. Lütfen daha sonra tekrar deneyin.',
    validation_error: 'Girdiğiniz bilgilerde hata var. Lütfen alanları kontrol edin.',
    route_not_found:
      'Bu noktalar arasında yürünebilir bir rota bulunamadı. Noktaları yol üzerine taşıyıp tekrar deneyin.',
    routing_unavailable:
      'Rota hesaplama servisine şu anda ulaşılamıyor. Lütfen birkaç dakika sonra tekrar deneyin.',
    audio_text_too_long: 'Durak metni sesli rehber için çok uzun.',
    audio_text_empty: 'Bu durak için seslendirilecek metin bulunamadı.',
    unsupported_voice: 'Seçilen ses profili bu dil için desteklenmiyor.',
    tts_unavailable: 'Ses üretim servisine şu anda ulaşılamıyor. Lütfen daha sonra tekrar deneyin.',
    storage_unavailable: 'Ses depolama servisine şu anda ulaşılamıyor. Lütfen daha sonra tekrar deneyin.',
  },
} as const;

export type Messages = typeof messages;
