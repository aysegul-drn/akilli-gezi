# 🗺️ ROADMAP: Akıllı Gezi ve Sesli Rehber Platformu

> Bu dosya kısa özettir. Ayrıntılar `roadmap/faz-N.md` dosyalarındadır (token dostu yapı: her oturumda yalnızca ilgili faz dosyası okunur).

## Temel İlkeler (Öncelik Sırası)
1. **Güvenlik:** Argon2id, HttpOnly JWT, CSRF, XSS sanitization, CSP, WAF, non-root konteyner, OWASP uyumu
2. **Performans ve Hız:** GIST + `ST_DWithin`, Redis cache, async API, Celery, HTTP Range, lazy load
3. **Kullanıcı Deneyimi (UX):** yükleme/hata/boş durumlar, erişilebilirlik, çok dil, düşük bant genişliği
4. **Front-End Tasarım Kalitesi:** marka paleti, tutarlı tasarım sistemi, strict TypeScript, bileşen düzeni

Ayrıntılı kurallar: `.cursor/rules/` klasörü.

## Teknolojiler ve Sürümler
> Başlamadan önce güncel kararlı sürümleri doğrulayıp bu tabloyu kesinleştirin.

| Katman | Teknoloji | Sürüm |
|---|---|---|
| Frontend | Next.js (App Router) | 16.5.x |
| Frontend | React | 19.3.x |
| Frontend | TypeScript (strict) | 5.5.x |
| Frontend | Tailwind CSS | 3.4.x |
| Frontend | Leaflet / (alternatif) Mapbox GL JS | 1.9.x / 3.x |
| Frontend | Zod | 3.23.x |
| Frontend | React Hook Form | 7.52.x |
| Frontend | Node.js (LTS) | 20.x |
| Backend | Python | 3.12 |
| Backend | FastAPI | 0.115.x |
| Backend | SQLAlchemy (Async) | 2.0.x |
| Backend | Pydantic | 2.8.x |
| Backend | Alembic | 1.13.x |
| Backend | argon2-cffi (Argon2id) | 23.1.x |
| Veri | PostgreSQL | 16 |
| Veri | PostGIS | 3.4 |
| Veri | Redis | 7.2 |
| Veri | Celery | 5.4.x |
| Rota | OSRM (osrm-backend) | 5.27.x |
| Ses | OpenAI TTS API / Edge-TTS | güncel API / 6.x |
| Depolama | MinIO (S3 uyumlu) | güncel kararlı sürüm |
| Altyapı | Nginx | 1.26.x |
| Altyapı | Docker / Docker Compose | 26.x / v2.29+ |
| CI/CD | GitHub Actions | - |
| Test | pytest / Playwright / k6 | 8.x / 1.4x / 0.5x |

## Faz Özeti
| Faz | Başlık | Dosya | Durum |
|---|---|---|---|
| 1 | Proje İskeleti, Docker Compose ve CI/CD Temeli | [faz-1.md](roadmap/faz-1.md) | [ ] |
| 2 | Veritabanı: PostgreSQL + PostGIS, Şema ve İndeksler | [faz-2.md](roadmap/faz-2.md) | [~] |
| 3 | Kimlik Doğrulama ve Oturum Güvenliği | [faz-3.md](roadmap/faz-3.md) | [ ] |
| 4 | Harita ve Rota Motoru (OSRM) | [faz-4.md](roadmap/faz-4.md) | [ ] |
| 5 | Koridor POI Servisi (`ST_DWithin`) | [faz-5.md](roadmap/faz-5.md) | [ ] |
| 6 | Sesli Rehber Üretimi (TTS, Celery, MinIO/S3) | [faz-6.md](roadmap/faz-6.md) | [ ] |
| 7 | Audio Player ve HTTP Range Streaming | [faz-7.md](roadmap/faz-7.md) | [ ] |
| 8 | Harici Entegrasyonlar: Otel, Araç Kiralama, GTFS/İETT | [faz-8.md](roadmap/faz-8.md) | [ ] |
| 9 | Güvenlik Sertleştirme (Nginx, WAF, CSP, TLS) | [faz-9.md](roadmap/faz-9.md) | [ ] |
| 10 | Test, Performans, Yayın ve Dokümantasyon | [faz-10.md](roadmap/faz-10.md) | [ ] |

## Çalışma Düzeni
- Her faz ayrı bir AI sohbetinde (chat) çalıştırılır; sohbete yalnızca ilgili `faz-N.md` ve kural dosyaları verilir.
- Fazlar sırayla çalıştırılır; her faz sonunda sistem çalışır durumda olmalıdır.
- Her faz için ayrı branch ve PR; Conventional Commits (`feat:`, `fix:`, `docs:`).
- Faz bitince ilgili kutular `[x]` yapılır ve commit'lenir.
