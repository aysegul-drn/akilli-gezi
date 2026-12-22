# Faz 5: Koridor POI Servisi (`ST_DWithin`)

**Durum:** [~] Kod yazıldı; backend birim testleri, lint, typecheck, format ve frontend build geçti. PostGIS entegrasyon testi, tarayıcı testi ve performans ölçümü PR'da (CI) veya yerelde yapılmalı  
**Önceki faz:** faz-4.md  
**Sonraki faz:** faz-6.md

## Hedef
Rota koridoru içindeki POI'leri milisaniyeler içinde listelemek.

## Görevler
- [x] `GET /api/v1/routes/{id}/corridor-pois` endpoint'i
- [x] `ST_DWithin` ile tampon (buffer) mesafesi parametresi (10–2000 m, varsayılan 300 m)
- [x] Kategori filtreleri: kafe, restoran, tarihi alan, otel, kamp, su kaynağı, dinlenme alanı
- [x] Rota boyunca sıralama (`ST_LineLocatePoint`)
- [x] Redis cache (rota + mesafe + kategori + dil + sayfa anahtarı)
- [x] Haritada POI katmanları ve filtre paneli
- [x] Sayfalama / sınır (limit en fazla 200, `has_more` bayrağı)
- [ ] Performans testi ve ölçüm raporu (aşağıdaki "Doğrulanmayanlar" bölümüne bakın)

## Kabul Kriterleri
- [ ] Tipik sorgu hedefi: yüzlerce ms altı, mümkünse onlarca ms (henüz ölçülmedi)
- [ ] Filtre değişince harita anında güncellenir (kod yazıldı; tarayıcıda doğrulanmadı)

## API Sözleşmesi
| Uç | Yetki | Girdi | Yanıt |
|---|---|---|---|
| `GET /api/v1/routes/{id}/corridor-pois` | Giriş gerekli; yalnızca rota sahibi; kullanıcı başına 120 istek / 60 sn | Yol: `id` (≥1). Sorgu: `distance_m` (10–2000, varsayılan 300), `categories` (tekrarlanabilir, boş = tümü), `locale` (`tr`/`en`), `limit` (1–200, varsayılan 100), `offset` (0–100000) | `items` (`id`, `category`, `location`, `name`, `description`, `distance_m`, `position`), `limit`, `offset`, `has_more`; `X-Cache` başlığı |

- Rota yoksa veya başkasına aitse 404 (`not_found`) döner; rota varlığı sızdırılmaz ve POI sorgusu çalışmaz.
- `position` rota üzerindeki konumdur (0 başlangıç, 1 bitiş); sonuçlar bu değere göre sıralıdır, eşitlikte `id` belirleyicidir.
- Geçersiz mesafe, kategori, dil, limit veya offset 422 (`validation_error`) ile reddedilir.

## Sorgu Tasarımı
- `pois.location` ve `routes.path` `geography` tipindedir; `ST_DWithin` metre cinsinden çalışır ve `ix_pois_location` GIST indeksini kullanır (Faz 2 şeması).
- `ST_LineLocatePoint` geometri üzerinde (boylam/enlem düzleminde) çalışır. Rota boyunca sıralama için yeterlidir; metrik mesafe `ST_Distance` (geography) ile hesaplanır.
- Sıralama `(position, id)` ile sabittir; OFFSET sayfalaması tutarlı kalır.
- Sayfa fazladan bir satır ister; `has_more` bu sayede kesin hesaplanır (COUNT sorgusu yok).

## Önbellek Stratejisi
- Anahtar: `poi:corridor:<sürüm>:<rota_id>:<mesafe>:<kategoriler|all>:<dil>:<limit>:<offset>`. Kategoriler sıralanır; seçim sırası anahtarı değiştirmez.
- TTL: `POI_CACHE_TTL_SECONDS` (varsayılan 900 sn). Yalnızca başarılı sorgular yazılır.
- Invalidation: POI verisi (seed, ileride yönetim) değişince `POI_CACHE_VERSION` artırılır. Rota yolu oluşturulduktan sonra değişmediği için rota kimliği anahtarda yeterlidir.
- Sahiplik kontrolü her istekte veritabanında yapılır; önbellek bu kontrolü atlamaz.
- Redis okuma/yazma hatası ve bozuk önbellek girdisi isteği engellemez; sorguya düşülür.

## Güvenlik ve Performans Notları
- **Yetkilendirme:** Yalnızca giriş yapmış rota sahibi. Demo rota (`owner_id` boş) bu uçtan görünmez; rota paylaşımı kapsam dışıdır.
- **Girdi sınırları:** Mesafe üst sınırı (2000 m), limit üst sınırı (200), kategori listesi uzunluk sınırı (7) ile sorgu maliyeti sınırlıdır.
- **Hız sınırı:** Kullanıcı başına 120 istek / 60 sn (Redis, fail-closed).
- **Yanıt:** `Cache-Control: no-store` (kişisel rota verisi).

## Yerel doğrulama (geçti)
- Backend: `ruff check`, `black --check` temiz. `pytest`: 169 birim testi geçti (koridor uçları: kimlik, sahiplik/404, filtre, sayfalama, önbellek hit/miss, bozuk önbellek, Redis arızası, çeviri düşüşü, girdi sınırları, hız sınırı, önbellek anahtarı).
- Frontend: `typecheck`, `lint` (`--max-warnings=0`), `format:check`, `build` geçti. `/rota` statik sayfa olarak üretildi.

## Doğrulanmayanlar (PR / CI'da yapılmalı)
- **PostGIS entegrasyon testi:** `tests/integration/test_corridor_database.py` yazıldı (mesafe eşiği, kategori filtresi, rota boyunca sıralama, GIST indeks kullanımı için `EXPLAIN`). Bu makinede PostgreSQL ve Docker yok; CI'daki `postgis/postgis:16-3.4` servisinde çalışır.
- **Performans ölçümü:** Sorgu süresi henüz ölçülmedi. Gerçek veriyle (binlerce POI) `EXPLAIN ANALYZE` çıktısı ve süre tablosu bu bölüme eklenmeli.
- **Tarayıcıda uçtan uca:** Filtre değişimi, harita POI katmanı ve kayıt sonrası akış gerçek backend ile denenmedi.

## Notlar ve Açık Kararlar
- **Yalnızca sahip:** Koridor uçları kayıtlı rotayı ve yalnızca rota sahibini kapsar. Rotaya herkesin erişmesi gerekirse (paylaşım) ayrı bir karar ve yetki modeli gerekir.
- **Kayıt sonrası görünüm:** POI'ler, rota kaydedildikten sonra gösterilir (kaydedilmemiş önizlemede rota kimliği yoktur).
- **Mesafe seçenekleri:** 100 m, 300 m, 1 km (arayüz); API 10–2000 m kabul eder.
- **Harita işaretçileri etkileşimsizdir;** klavye erişimi rota boyunca sıralı listede sağlanır.
- **Dosya konumu:** `ROADMAP.md` faz dosyalarını `roadmap/` altında gösteriyor, bu dosya `docs/` altında. Tutarlılık için birini seçin (Faz 1'de de not edilmişti).

## Bu Fazda 4 İlke Kontrolü
- **Güvenlik:** Giriş ve sahiplik kontrolü (404), Pydantic girdi sınırları, hız sınırı, `no-store`, kullanıcı girdisi yok (ad ve açıklama veritabanından okunur), SQL parametreli (SQLAlchemy ifadeleri).
- **Performans ve Hız:** `geography` + GIST + `ST_DWithin`; Redis önbelleği (TTL + sürüm); `selectinload` ile N+1 yok; sayfalama zorunlu; harita katmanı gereksiz yeniden çizilmez (sabit boş dizi); Leaflet `dynamic import` ile yüklenir.
- **Kullanıcı Deneyimi (UX):** Filtre paneli (klavye erişilebilir, 44px hedefler); iskelet yükleme; hata + yeniden deneme; boş durum; "en az bir kategori" uyarısı; sonuç sayısı; eski isteğin geç yanıtı yok sayılır; tüm metinler `tr.ts` içinde.
- **Front-End Tasarım Kalitesi:** POI simgeleri rota işaretçileriyle aynı stil ailesinde (aynı kenarlık, marka token'ları); `any` yok; `dangerouslySetInnerHTML` yok (simge yolları sabit, etiket kaçışlı).

## Faz Bitiş Adımları
- [x] Branch: `faz-5-koridor-poi` oluşturuldu ve değişiklikler commit'lendi
- [ ] PR açıldı ve birleştirildi (CI yeşil olmalı; PostGIS entegrasyon testi ve performans ölçümü doğrulanmalı)
- [ ] Bu dosyadaki tüm kutular işaretlendi (ölçüm, PR ve tarayıcı kabul kriterleri açık)
- [ ] `ROADMAP.md` özet tablosu güncellendi
