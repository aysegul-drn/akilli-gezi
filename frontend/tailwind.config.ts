import type { Config } from 'tailwindcss';

// Marka renk token'ları: sabit hex değerleri bileşenlere gömülmez,
// yalnızca burada tanımlanır ve Tailwind sınıfları (ör. bg-forest) üzerinden kullanılır.
const config: Config = {
  content: ['./src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        forest: {
          DEFAULT: '#1b4332',
          // Doğa Yeşili (ana)
        },
        earth: {
          DEFAULT: '#8d5b4c',
          // Toprak Kahvesi (ikincil)
        },
        leaf: {
          DEFAULT: '#52b788',
          // Açık Yeşil Vurgu (vurgu / CTA)
        },
        cream: {
          DEFAULT: '#f8f9fa',
          // Krem / Beyaz (arka plan)
        },
      },
    },
  },
  plugins: [],
};

export default config;
