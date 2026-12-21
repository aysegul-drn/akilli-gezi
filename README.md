# Akıllı Gezi ve Sesli Rehber Platformu

Yapay zeka destekli sesli rehber, PostGIS koridor analizi ve çok dilli akış sunan seyahat platformu.

- Proje tanımı: [PROJE_MAKALESI.md](PROJE_MAKALESI.md)
- Yol haritası: [ROADMAP.md](ROADMAP.md) ve [roadmap/](roadmap/)
- AI kuralları: [.cursor/rules/](.cursor/rules/)

## Hızlı Başlangıç
```bash
cp .env.example .env          # değerleri doldurun (change-me alanları)
docker compose up --build     # frontend :3000, backend :8000, postgres, redis, minio
curl http://127.0.0.1:8000/health
```

Git ve dal kuralları: [docs/GIT.md](docs/GIT.md)

## Klasör Yapısı
```
frontend/   Next.js uygulaması
backend/    FastAPI uygulaması
infra/      Nginx, Docker yapılandırmaları
roadmap/    faz-1.md ... faz-10.md
docs/       ek dokümantasyon
```
