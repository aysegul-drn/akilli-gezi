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
  },
} as const;

export type Messages = typeof messages;
