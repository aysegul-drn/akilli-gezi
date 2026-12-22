# Faz 2: Veritabanı: PostgreSQL + PostGIS, Şema ve İndeksler

**Durum:** [~] Kod yazıldı ve yerelde doğrulandı; PR açılması ve CI doğrulaması bekliyor  
**Önceki faz:** faz-1.md  
**Sonraki faz:** faz-3.md

## Hedef
Mekansal veri modelini ve migrasyon altyapısını oluşturmak.

## Görevler
- [x] PostGIS uzantısını etkinleştir (migration ile)
- [x] SQLAlchemy 2.0 (async) modelleri: User, Route, Poi, Stop, AudioGuide
- [x] Geometri kolonları (`geography(Point,4326)`, `geography(LineString,4326)`)
- [x] GIST mekansal indeksleri
- [x] Alembic migrasyonları
- [x] Pydantic v2 şemaları (request/response ayrımı)
- [x] Seed verisi: örnek rota ve POI'ler
- [x] Repository/servis katmanı ayrımı

## Kabul Kriterleri
- [x] Migrasyonlar sıfırdan çalışır ve geri alınabilir
- [x] `EXPLAIN ANALYZE` ile GIST indeksinin kullanıldığı doğrulanır

### Yerel doğrulama (geçti)
- Ortam: PostgreSQL 16.9 + PostGIS 3.7.0, yerel kurulum (Docker kurulu olmadığı için). Docker imajı (`postgis/postgis:16-3.4`) ile PostgreSQL majör sürümü aynıdır; PostGIS minör sürümü farklıdır (3.7 / 3.4).
- `alembic upgrade head` boş veritabanında çalıştı; `alembic check` "No new upgrade operations" verdi (model ↔ migrasyon uyumlu)
- `downgrade base` → `upgrade head` döngüsü başarılı (PostGIS uzantısı dahil)
- `python -m app.db.seed` çalıştı; ikinci çalıştırma hiçbir şey eklemedi (idempotent)
- Testler: 28 geçti (birim + entegrasyon; entegrasyon testleri `TEST_DATABASE_URL` ile gerçek PostGIS üzerinde)
- `ruff check .` ve `black --check .` geçti
- `EXPLAIN ANALYZE` (50.000 sentetik POI, varsayılan planlayıcı ayarları):

```
Bitmap Heap Scan on pois  (actual time=6.462..6.585 rows=20 loops=1)
  ->  Bitmap Index Scan on ix_pois_location  (actual time=0.127..0.127 rows=35 loops=1)
        Index Cond: (location && _st_expand(...::geography, 500))
Execution Time: 7.251 ms
```

### Notlar ve Açık Kararlar
- **Docker / CI doğrulaması:** Docker bu makinede kurulu değil; `docker compose up`, backend imajı derlemesi ve CI'daki PostGIS servisi PR'da doğrulanmalı. CI backend işine `postgis/postgis:16-3.4` servisi eklendi, böylece entegrasyon testleri CI'da da çalışır.
- **Süper kullanıcı gereksinimi:** `CREATE EXTENSION postgis` süper kullanıcı yetkisi ister. `postgis/postgis` imajında `POSTGRES_USER` varsayılan olarak süper kullanıcıdır; başka bir ortamda bu yetki yoksa uzantı önceden kurulmalıdır.
- **Migrasyon çalıştırma:** `backend/` dizininden `alembic upgrade head`. Docker'da: `docker compose run --rm backend alembic upgrade head`.
- **Seed verisi:** Koordinatlar yaklaşıktır ve yalnızca geliştirme/demo içindir. Kafe, lokanta, otel ve su noktaları "Örnek veri" olarak etiketlidir.
- **Okuma uçları yok:** Bu fazda HTTP uçları eklenmedi; rota/POI uçları Faz 4 ve 5'te eklenecek. Repository ve servis katmanı hazır ve entegrasyon testleriyle doğrulandı.
- **Çok dil:** Yalnızca POI metinleri `poi_translations` tablosunda dil bazlıdır (`tr`, `en`). Rota ve durak adları tek dildir.
- **Ses dosyaları:** `audio_guides` tablosu şemada hazır; dosya üretimi ve MinIO anahtarları Faz 6'da doldurulacak.
- **Dosya konumu:** Bu dosya `docs/` altında, ancak `ROADMAP.md` faz dosyalarını `roadmap/` altında gösteriyor. Tutarlılık için birini seçin (Faz 1'de de not edilmişti).

## Bu Fazda 4 İlke Kontrolü
- **Güvenlik:** Tüm sorgular ORM / parametreli (`text()` içinde yalnızca bağlı parametreler); veritabanı şifresi `SecretStr` ile okunur ve URL'de maskelenir; yanıt şemaları hassas alan içermez; e-posta `EmailStr` ile doğrulanır ve küçük harfe çevrilir.
- **Performans ve Hız:** Tüm mekansal kolonlarda GIST indeksi (birim test ile zorunlu kılındı); `selectinload` ile N+1 yok ve ilişkiler `lazy="raise"` (yanlışlıkla tembel yükleme hata verir); listelerde zorunlu sayfalama (`limit` ≤ 100); bağlantı havuzu ayarları (`DB_POOL_SIZE`, `DB_MAX_OVERFLOW`, `pool_pre_ping`).
- **Kullanıcı Deneyimi (UX):** Seed verisiyle arayüzün boş görünmemesi; POI çevirisi yoksa varsayılan dile (`tr`) düşülür.
- **Front-End Tasarım Kalitesi:** Veri modeli çok dilli alan yapısıyla tasarlandı (`poi_translations`); kategoriler sabit bir kümeden seçilir (`PoiCategory`).

## Faz Bitiş Adımları
- [x] Branch: `faz-2-veritabani` oluşturuldu ve değişiklikler commit'lendi
- [ ] PR açıldı ve birleştirildi (CI yeşil olmalı)
- [x] Bu dosyadaki tüm kutular işaretlendi (PR adımı hariç)
- [x] `ROADMAP.md` özet tablosu güncellendi
