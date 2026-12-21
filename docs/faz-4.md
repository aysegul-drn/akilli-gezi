# Faz 4: Harita ve Rota Motoru (OSRM)

**Durum:** [~] Kod yazıldı; birim testleri ve frontend doğrulaması geçti. Docker/OSRM uçtan uca ve PostGIS entegrasyon testi PR'da (CI) doğrulanmalı  
**Önceki faz:** faz-3.md  
**Sonraki faz:** faz-5.md

## Hedef
İnteraktif harita ve OSRM ile rota çizimini sağlamak.

## Görevler
- [x] OSRM servisini compose'a ekle (örnek bölge verisi; isteğe bağlı `osrm` profili)
- [x] Backend `/api/v1/routes/plan` endpoint'i: OSRM entegrasyonu (async httpx, zaman aşımlı)
- [x] Rota sonucunu LineString olarak kaydet (`POST /api/v1/routes`, duraklar `Stop` olarak)
- [x] Leaflet harita bileşeni (yalnızca istemcide, `dynamic import` ile)
- [x] Başlangıç/bitiş seçimi, ara durak ekleme (haritaya tıklama ve "merkezi ekle")
- [x] Özel marker ikonları (tek stil ailesi, marka token'ları)
- [x] Rota sonuçlarının Redis'te önbelleğe alınması (TTL + sürüm anahtarı)
- [x] Hata durumları: OSRM erişilemez (503), rota bulunamadı (422), hız sınırı (429)

## Kabul Kriterleri
- [ ] Kullanıcı haritada rota çizebilir ve kaydedebilir (gerçek OSRM verisiyle Docker'da doğrulanmalı)
- [x] Aynı rota ikinci istekte cache'ten gelir (`X-Cache: MISS` → `HIT`, OSRM'e tek çağrı; API ve birim testleri)

## API Sözleşmesi
| Uç | Yetki | Girdi | Yanıt |
|---|---|---|---|
| `POST /api/v1/routes/plan` | Herkes (IP başına 30 istek / 60 sn), CSRF | `points`: 2–10 koordinat (`lat`, `lng`) | `path`, `distance_m`, `duration_s`; `X-Cache` başlığı |
| `POST /api/v1/routes` | Giriş gerekli, kullanıcı başına 20 kayıt / saat, CSRF | `name` (1–200), `stops`: 2–10 durak (`lat`, `lng`, `name`) | 201 `RouteResponse` (`id`, `name`, `path`, `stops`) |

- Kayıtta geometri istemciden alınmaz; sunucu noktaları OSRM'e yeniden sorar ve yolu `LINESTRING` olarak saklar.
- Ardışık aynı nokta, 10'dan fazla nokta ve geçersiz koordinat 422 ile reddedilir.
- Ad ve durak adları `sanitize_plain_text` ile temizlenir (HTML etiketleri çıkarılır).

## Önbellek Stratejisi
- Anahtar: `route:plan:<sürüm>:foot:<sha256>`. Koordinatlar 6 ondalığa yuvarlanır (~0,1 m); nokta sırası anahtarı değiştirir.
- TTL: `ROUTE_CACHE_TTL_SECONDS` (varsayılan 86400 sn). Yalnızca başarılı OSRM yanıtları yazılır.
- Invalidation: OSRM verisi (harita) değişince `ROUTE_CACHE_VERSION` artırılır; eski anahtarlar TTL ile düşer.
- Redis önbellek hatası rota hesabını engellemez (OSRM'e düşülür). Hız sınırı ise fail-closed'dır (Faz 3 kararı): Redis yoksa 503.

## Yerel doğrulama (geçti)
- Backend: `ruff check`, `black --check` temiz. `pytest`: birim testleri geçti (OSRM istemcisi: URL biçimi, ayrıştırma, hata eşlemesi; planlayıcı önbelleği: cache hit/miss, TTL, bozuk girdi, Redis arızası; API: CSRF, kimlik, doğrulama, hız sınırı, `LINESTRING` kaydı, ad temizleme, 503'te kayıt yapılmaması).
- Frontend: `typecheck`, `lint` (`--max-warnings=0`), `format:check`, `build` geçti. `/rota` statik sayfa olarak üretildi.

## Doğrulanmayanlar (PR / CI'da yapılmalı)
- **PostGIS entegrasyon testi:** `tests/integration/test_routes_database.py` yazıldı ancak bu makinede çalıştırılamadı. Yerel PostgreSQL kümesi, Windows kullanıcı adındaki `ü` karakteri nedeniyle başlatılamadı. CI'daki `postgis/postgis:16-3.4` servisi bu testi çalıştırır.
- **Docker ve OSRM:** Docker bu makinede kurulu değil. `osrm-prepare` ve `osrm` servisleri çalıştırılmadı; OSRM'in gerçek yanıtı yerine OSRM v5 API sözleşmesine göre yazılmış taklitler kullanıldı. Doğrulanacaklar: `osrm/osrm-backend:v5.27.1` imajı, `/opt/foot.lua` profili, `osmium-tool` kurulumu ve bölge çıkarımı, `osrm-routed` başlangıcı.
- **Tarayıcıda uçtan uca:** Harita etkileşimi, kayıt akışı ve oturum yönlendirmesi gerçek backend + OSRM ile denenmedi.

## Notlar ve Açık Kararlar
- **Örnek bölge:** OSRM verisi Tarihi Yarımada çevresini (`28.93,40.99` – `29.00,41.04`) kapsar. Bu alan dışındaki noktalar 422 `route_not_found` döner. Bölge `OSM_BBOX` ile değiştirilebilir.
- **Profil:** Yürüyüş (`foot`). Araç veya bisiklet profili gerekirse ayrı önbellek sürümü ile eklenir.
- **OSM karo sunucusu:** Geliştirme için OpenStreetMap karoları kullanılır. Bunlar üretim için uygun değildir (kullanım politikası). Üretimde `NEXT_PUBLIC_MAP_TILE_URL` ile kendi karo sunucunuz tanımlanmalı; CSP kuralları Faz 9'da eklenecek.
- **Klavye erişilebilirliği:** Haritaya tıklama fare/dokunma içindir. Klavye ile aynı işlem için "Harita merkezini nokta olarak ekle" düğmesi ve nokta listesinde kaldırma düğmeleri vardır. Harita üzerinde koordinat girişi yoktur.
- **Giriş sonrası durum:** Giriş yapmamış kullanıcı rota kaydetmek için giriş sayfasına gider; hesaplanan rota sayfa geçişiyle kaybolur. Bu kabul edilmiştir; taslak saklama sonraki bir iyileştirmedir.
- **Hata kodları:** `route_not_found` (422) ve `routing_unavailable` (503) istemciye kararlı kodlarla döner; OSRM iç yanıtı sızdırılmaz.
- **Okuma uçları:** `GET /api/v1/routes` ve `GET /api/v1/routes/{id}` için servis metotları hazır, uç eklenmedi (kullanıcıya özel rota listesi Faz 5 / hesap kapsamında).
- **Dosya konumu:** Bu dosya `docs/` altında, ancak `ROADMAP.md` faz dosyalarını `roadmap/` altında gösteriyor. Tutarlılık için birini seçin (Faz 1'de de not edilmişti).

## Bu Fazda 4 İlke Kontrolü
- **Güvenlik:** Koordinat aralığı ve nokta sayısı sınırı (Pydantic); CSRF her POST'ta; kayıt için giriş; geometri sunucuda yeniden hesaplanır; OSRM çağrısı zaman aşımlı (varsayılan 5 sn, bağlantı 2 sn); hata ayrıntısı sızdırılmaz; isim alanları sanitize edilir; yanıtlar `no-store`; OSRM `osrm_base_url` yalnızca yapılandırmadan okunur (kullanıcı girdisi değil).
- **Performans ve Hız:** OSRM isteği asenkron (olay döngüsü bloklanmaz); tek paylaşımlı HTTP istemcisi; Redis önbelleği (TTL + sürüm); harita bileşeni `dynamic import` ile `ssr: false` (Leaflet yalnızca istemcide yüklenir); harita yalnızca yeni rota geldiğinde sığdırılır; N+1 yok (`selectinload` mevcut desen).
- **Kullanıcı Deneyimi (UX):** Yükleme durumları (harita iskeleti, düğme `aria-busy`, oturum kontrolü); hata durumları ve anlaşılır Türkçe mesajlar; boş durum ("Henüz nokta yok"); nokta sınırı bildirimi; rota değişince eski sonuç temizlenir; geç gelen eski yanıt yok sayılır; tüm metinler `tr.ts` içinde.
- **Front-End Tasarım Kalitesi:** Marka token'ları (`forest`, `earth`, `leaf`, `cream`); işaretçiler tek stil ailesinde; rota çizgisi `stroke-forest` ile boyanır (satır içi renk yok); tekrar eden parçalar `Button`, `TextField`; `any` yok; `dangerouslySetInnerHTML` yok (işaretçi HTML'i yalnızca sabit değerlerle ve kaçışlı biçimde üretilir).

## Faz Bitiş Adımları
- [x] Branch: `faz-4-harita-rota` oluşturuldu ve değişiklikler commit'lendi
- [ ] PR açıldı ve birleştirildi (CI yeşil olmalı; Docker/OSRM ve PostGIS entegrasyonu doğrulanmalı)
- [x] Bu dosyadaki tüm kutular işaretlendi (PR adımı ve uçtan uca kabul kriteri hariç)
- [x] `ROADMAP.md` özet tablosu güncellendi
