# Faz 2: Veritabanı: PostgreSQL + PostGIS, Şema ve İndeksler

**Durum:** [ ] Başlamadı  
**Önceki faz:** faz-1.md  
**Sonraki faz:** faz-3.md

## Hedef
Mekansal veri modelini ve migrasyon altyapısını oluşturmak.

## Görevler
- [ ] PostGIS uzantısını etkinleştir (migration ile)
- [ ] SQLAlchemy 2.0 (async) modelleri: User, Route, Poi, Stop, AudioGuide
- [ ] Geometri kolonları (`geography(Point,4326)`, `geography(LineString,4326)`)
- [ ] GIST mekansal indeksleri
- [ ] Alembic migrasyonları
- [ ] Pydantic v2 şemaları (request/response ayrımı)
- [ ] Seed verisi: örnek rota ve POI'ler
- [ ] Repository/servis katmanı ayrımı

## Kabul Kriterleri
- [ ] Migrasyonlar sıfırdan çalışır ve geri alınabilir
- [ ] `EXPLAIN ANALYZE` ile GIST indeksinin kullanıldığı doğrulanır

## Bu Fazda 4 İlke Kontrolü
- **Güvenlik:** Parametreli sorgular; ham SQL string birleştirme yok
- **Performans ve Hız:** GIST indeks, gereksiz kolon ve N+1 yok, bağlantı havuzu ayarı
- **Kullanıcı Deneyimi (UX):** Seed verisiyle arayüzün boş görünmemesi
- **Front-End Tasarım Kalitesi:** Veri modeli UI ihtiyaçlarına göre (çok dilli alan yapısı) tasarlanır

## Faz Bitiş Adımları
- [ ] Branch: `faz-2-...` PR açıldı ve birleştirildi
- [ ] Bu dosyadaki tüm kutular işaretlendi
- [ ] `ROADMAP.md` özet tablosu güncellendi
