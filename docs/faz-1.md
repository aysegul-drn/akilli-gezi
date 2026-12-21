# Faz 1: Proje İskeleti, Docker Compose ve CI/CD Temeli

**Durum:** [~] Dosyalar oluşturuldu ve yerelde doğrulandı; Docker ve CI doğrulaması bekliyor  
**Önceki faz:** -  
**Sonraki faz:** faz-2.md

## Hedef
Monorepo yapısını, konteyner altyapısını ve CI hattını kurmak.

## Görevler
- [x] Monorepo klasörleri: `frontend/`, `backend/`, `infra/`, `docs/`
- [x] `.gitignore`, `.env.example`, `README.md` oluştur
- [x] Backend Dockerfile (Python 3.12, non-root kullanıcı)
- [x] Frontend Dockerfile (Node 20 LTS, non-root kullanıcı)
- [x] `docker-compose.yml`: frontend, backend, postgres(postgis), redis, minio
- [x] GitHub Actions: lint + test + build iş akışı
- [x] Pre-commit: ruff, black, eslint, prettier
- [x] Conventional Commits ve branch stratejisini `docs/GIT.md` içinde belirle

## Kabul Kriterleri
- [ ] `docker compose up` ile tüm servisler ayağa kalkar (Docker bu makinede kurulu değil; çalıştırılmadı)
- [ ] CI hattı yeşil geçer (depo henüz GitHub'a gönderilmedi)

### Yerel doğrulama (geçti)
- Backend: `ruff check`, `black --check`, `pytest` (2 test) geçti; `uvicorn` ile `/health` 200 döndü
- Frontend: `typecheck`, `lint` (`any` yasağı dahil), `format:check`, `build` geçti; standalone sunucu 200 döndü
- Docker Compose dosyası YAML olarak ayrıştırıldı (5 servis); Docker kurulu olmadığı için `docker compose config` ve imaj derlemesi yapılamadı

### Düzeltmeler
- Prettier, 10 dosyada CRLF satır sonu nedeniyle başarısız oluyordu; bu dosyalar LF'ye çevrildi (CI Linux'ta LF kullanır). Git'e eklenmeden önce `.gitattributes` (`* text=auto eol=lf`) eklenmesi önerilir.
- `next build`, önceki `.next` klasörü silinerek yeniden çalıştırıldı (OneDrive kilidi kaynaklı `ENOTEMPTY` hatası)

## Bu Fazda 4 İlke Kontrolü
- **Güvenlik:** Secret'lar yalnızca `.env`; imajlarda secret yok; konteynerler non-root; veritabanı/Redis/MinIO yalnızca `127.0.0.1`'e bağlı; Next.js 16.5.3 ve React 19 ile Next.js güvenlik açıkları kapatıldı (kalan tek üretim uyarısı: `zod <4.6.6`)
- **Performans ve Hız:** Çok aşamalı (multi-stage) build ile küçük imaj; bağımlılık cache'i
- **Kullanıcı Deneyimi (UX):** Tek komutla ayağa kalkan geliştirici deneyimi
- **Front-End Tasarım Kalitesi:** Tailwind kurulumu ve renk token'ları (`#1b4332`, `#8d5b4c`, `#52b788`, `#f8f9fa`) tanımlanır

## Notlar ve Açık Kararlar
- **MinIO imajı:** Resmi `minio/minio` Docker Hub'dan kaldırıldı ve topluluk sürümü arşivlendi. Varsayılan olarak `pgsty/silo` (topluluk fork'u) kullanılır; `.env` içindeki `MINIO_IMAGE` ile değiştirilebilir. Konteyner içinde `server` komutunun çalıştığı Docker ile doğrulanmalı.
- **Dosya konumu:** Bu dosya `docs/` altında, ancak `ROADMAP.md` faz dosyalarını `roadmap/` altında gösteriyor. Tutarlılık için birini seçin.

## Faz Bitiş Adımları
- [ ] Branch: `faz-1-...` PR açıldı ve birleştirildi (depo henüz git deposu değil)
- [ ] Bu dosyadaki tüm kutular işaretlendi (kabul kriterleri bekliyor)
- [ ] `ROADMAP.md` özet tablosu güncellendi
