# 🗺️ Akıllı Gezi ve Sesli Rehber Platformu - Proje Tanım Makalesi

**Doküman Kodu:** B Kriteri (Proje Tanım ve Kapsam Makalesi)  
**Proje Adı:** Akıllı Gezi ve Sesli Rehber Platformu  
**Sürüm:** 1.0.0  

---

## 1. Problem Tanımı (Problem Definition)

Günümüzde bireysel seyahat eden gezginler, kültür turistleri ve doğa yürüyüşçüleri rota planlama ve gezi deneyimi sırasında ciddi kopukluklar ve operasyonel zorluklar yaşamaktadır:

1. **Parçalı ve Kopuk Planlama Süreçleri:** Kullanıcılar rota çizmek için bir harita uygulaması, konaklama için ayrı bir otel platformu, ulaşım için araç kiralama veya toplu taşıma (GTFS/İETT) uygulamaları arasında sürekli geçiş yapmak zorunda kalmaktadır.
2. **Rehberlik Hizmetlerinde Erişilebilirlik ve Yüksek Maliyet:** Profesyonel turist rehberlerine erişim hem maliyetli hem de bireysel, esnek zamanlı geziler için pratik değildir. Mevcut harita uygulamaları ise mekanların tarihi, kültürel ve coğrafi derinliğini sunamamaktadır.
3. **Mekansal ve Bağlamsal Bilgi Eksikliği:** Standart navigasyon sistemleri kullanıcıyı yalnızca A noktasından B noktasına götürmeye odaklanır; rota üzerindeki (koridor içi) tarihi noktaları, yöresel restoranları veya dinlenme alanlarını akıllı bir mekansal filtreleme ile sunmaz.
4. **Çevrimdışı/Düşük Bant Genişliği ve Çoklu Dil Bariyerleri:** Farklı dillerde akıcı, kesintisiz ve düşük gecikmeli sesli anlatım sunan modern bir web altyapısının eksikliği yabancı ve yerli turistlerin deneyimini kısıtlamaktadır.

---

## 2. Çözüm Mimarisi (Solution Architecture)

Bu problemlere çözüm olarak geliştirilen **Akıllı Gezi ve Sesli Rehber Platformu**; yüksek performanslı mekansal sorgular yapabilen, yapay zeka destekli sesli rehberlik sunan ve uçtan uca güvenlik standartlarıyla donatılmış modern bir web platformudur.

### 2.1. Teknoloji Yığını ve Katmanlı Mimari

* **İstemci Katmanı (Frontend):** 
  * **Next.js 14+ (App Router)** ve **TypeScript** ile tip güvenli, SEO uyumlu ve yüksek performanslı arayüz.
  * **Tailwind CSS** ile doğa ve tarih temasına uygun renk paleti (Doğa Yeşili `#1b4332`, Toprak Kahvesi `#8d5b4c`, Açık Yeşil Vurgu `#52b788`, Krem/Beyaz `#f8f9fa`).
  * **Leaflet / Mapbox** entegrasyonu ile interaktif harita, özel durak işaretçileri (marker) ve özel geliştirilmiş **Audio Player** (ses oynatıcı) bileşeni.
  * **Zod + React Hook Form** ile istemci tarafında sıkı veri doğrulama.

* **Uygulama ve API Katmanı (Backend):**
  * **Python 3.12** ve **FastAPI** üzerinde asenkron (async/await) RESTful API mimarisi.
  * **SQLAlchemy 2.0 (Async)** ve **Pydantic v2** ile katı veri şeması ve ORM tabanlı güvenli veritabanı işlemleri.
  * **OSRM (Open Source Routing Machine)** entegrasyonu ile dinamik ve optimize edilmiş rota çizimi.

* **Mekansal Veritabanı ve Önbellekleme (Data & Caching):**
  * **PostgreSQL + PostGIS** uzantısı ve **GIST** mekansal indeksleme kullanılarak milisaniyeler içinde `ST_DWithin` algoritmasıyla rota koridoru içindeki POI (kafe, restoran, tarihi alan, otel) filtrelemesi.
  * **Redis** ile sık sorgulanan rotaların ve POI verilerinin önbelleğe alınması (TTL yönetimi) ve hız sınırlandırma (Rate Limiting).
  * **Celery** ile arka planda asenkron ses üretimi ve ağır veri işleme kuyrukları.

* **Sesli Rehber ve Medya Akışı (TTS & Streaming):**
  * **OpenAI TTS / Edge-TTS** motorları kullanılarak durak metinlerinden çoklu dilde doğal insan sesine yakın ses dosyalarının otomatik üretimi.
  * Üretilen ses dosyalarının **S3 / MinIO** nesne depolama alanında saklanması ve **HTTP Range** protokolü ile kesintisiz (streaming) olarak kullanıcıya aktarılması.

* **Harici Entegrasyon Adaptörleri:**
  * Konaklama/otel arama modülü, araç kiralama ofisleri ve **GTFS / İETT** toplu taşıma sefer verilerinin tek bir rota üzerinde birleştirilmesi.

* **Güvenlik ve DevOps Mimarisi (Security & Infrastructure):**
  * **Kimlik Doğrulama ve Şifreleme:** **Argon2id** algoritması ile şifre hashleme, **HttpOnly Cookie** tabanlı JWT oturum yönetimi, CSRF koruması.
  * **Veri ve Ağ Güvenliği:** RFC 5322 (E-posta) ve E.164 (Telefon) standartlarında girdi doğrulama, XSS önleyici Input Sanitization, **Nginx Reverse Proxy** üzerinde WAF, CSP başlıkları ve SSL/TLS sertifikasyonu.
  * **Konteynerizasyon:** Tüm servislerin izole ve non-root Docker konteynerleri içerisinde **Docker Compose** ve CI/CD (GitHub Actions) hattı ile yönetilmesi.

```text
+-----------------------------------------------------------------------------------+
|                        İSTEMCİ KATMANI (Next.js 14 + TypeScript)                  |
|   [Leaflet/Mapbox Harita]   [Özel Audio Player]   [Zod Formlar]   [Yeşil/Kahve UI]|
+-----------------------------------------+-----------------------------------------+
                                          | HTTPS / TLS (Nginx Reverse Proxy + WAF)
                                          v
+-----------------------------------------------------------------------------------+
|                        UYGULAMA KATMANI (FastAPI + Python 3.12)                   |
|  [Auth & Argon2id]  [OSRM Rota Motoru]  [Koridor POI Servisi]  [Dış API Adaptörü] |
+------------+----------------------------+----------------------------+------------+
             |                            |                            |
             v                            v                            v
+-------------------------+  +-------------------------+  +-------------------------+
|   SPATIAL VERİTABANI    |  |   CACHE & ASENKRON İŞ   |  |  SES MOTORU & DEPOLAMA  |
| PostgreSQL + PostGIS    |  | Redis (Cache/RateLimit) |  | OpenAI / Edge-TTS       |
| (GIST İndeks, ST_DWithin|  | Celery Worker Kuyruğu   |  | MinIO / S3 (HTTP Range) |
+-------------------------+  +-------------------------+  +-------------------------+
```

---

## 3. Hedef Kitle (Target Audience)

Platform, seyahat deneyimini kişiselleştirmek ve dijitalleştirmek isteyen dört ana kullanıcı segmentine hitap etmektedir:

1. **Bağımsız Gezginler ve Sırt Çantalılar (Solo Travelers & Backpackers):** Kendi rotasını özgürce planlamak isteyen, bireysel rehberlik maliyetlerinden kaçınan ve bütçe dostu konaklama/ulaşım alternatiflerini tek ekranda görmek isteyen kullanıcılar.
2. **Kültür, Sanat ve Tarih Meraklıları:** Ziyaret ettikleri müze, ören yeri ve tarihi yapıların arka plan hikayelerini, mimari özelliklerini yerinde ve profesyonel bir sesli anlatımla dinlemek isteyen yerli ve yabancı turistler.
3. **Doğa Sporcuları, Kampçılar ve Macera Tutkunları:** Şehir dışı rotalarda ve doğa yürüyüşü parkurlarında PostGIS tabanlı coğrafi koridor analizleri sayesinde rota üzerindeki kamp alanlarını, su kaynaklarını ve dinlenme noktalarını takip eden kullanıcılar.
4. **Turizm İşletmeleri, Yerel Rehberler ve Belediyeler:** Kültürel miras rotalarını dijitalleştirmek isteyen yerel yönetimler ile rota üzerinde konaklama, yeme-içme ve araç kiralama hizmeti sunan yerel işletmeler.

---

## 4. Kazanımlar ve Değer Önerisi (Key Deliverables & Value Proposition)

Projenin tamamlanmasıyla birlikte hem son kullanıcılara hem de yazılım mühendisliği ekosistemine sunulacak temel kazanımlar şunlardır:

* **Bütünleşik "Tek Durak" Seyahat Deneyimi:** Rota çizimi, sesli rehberlik, otel rezervasyonu, araç kiralama ve toplu taşıma verilerinin tek bir platformda birleştirilmesiyle seyahat planlama süresinde ciddi zaman tasarrufu sağlanması.
* **Akıllı Coğrafi Koridor Optimizasyonu:** PostGIS `ST_DWithin` mekansal sorguları sayesinde kullanıcının rotasından sapmadan erişebileceği en uygun durakların (POI) milisaniyeler içinde listelenmesi.
* **Erişilebilir ve Çok Dilli Sesli Rehberlik:** Yapay zeka destekli TTS ve HTTP Range streaming teknolojisi ile internet hızının düşük olduğu bölgelerde dahi takılmadan çalışan, çok dilli dijital rehberlik altyapısı.
* **Kurumsal Düzeyde Güvenlik ve Performans:** Argon2id şifreleme, katı tip güvenliği (Strict Type Safety), XSS/CSRF korumaları ve Redis önbellekleme mimarisi ile OWASP standartlarına tam uyumlu, ölçeklenebilir bir referans yazılım mimarisi.
* **Modüler ve Sürdürülebilir Geliştirme Altyapısı:** 10 fazlı yol haritası, token dostu dokümantasyon yapısı ve konteynerize edilmiş mikroservis/modüler mimari sayesinde yeni özelliklerin sisteme kolayca entegre edilebilmesi.