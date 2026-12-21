# Faz 5: Koridor POI Servisi (`ST_DWithin`)

**Durum:** [ ] Başlamadı  
**Önceki faz:** faz-4.md  
**Sonraki faz:** faz-6.md

## Hedef
Rota koridoru içindeki POI'leri milisaniyeler içinde listelemek.

## Görevler
- [ ] `/routes/{id}/corridor-pois` endpoint'i
- [ ] `ST_DWithin` ile tampon (buffer) mesafesi parametresi
- [ ] Kategori filtreleri: kafe, restoran, tarihi alan, otel, kamp, su kaynağı
- [ ] Rota boyunca sıralama (`ST_LineLocatePoint`)
- [ ] Redis cache (rota + mesafe + kategori anahtarı)
- [ ] Haritada POI katmanları ve filtre paneli
- [ ] Sayfalama / sınır (limit) uygulaması
- [ ] Performans testi ve ölçüm raporu

## Kabul Kriterleri
- [ ] Tipik sorgu hedefi: yüzlerce ms altı, mümkünse onlarca ms
- [ ] Filtre değişince harita anında güncellenir

## Bu Fazda 4 İlke Kontrolü
- **Güvenlik:** Mesafe ve limit parametrelerine üst sınır; girdi doğrulama
- **Performans ve Hız:** Ana ilke: `EXPLAIN ANALYZE`, `geography` ve GIST kullanımı; cache
- **Kullanıcı Deneyimi (UX):** Filtre paneli, iskelet (skeleton) yükleme, boş sonuç mesajı
- **Front-End Tasarım Kalitesi:** POI kartları ve kategori ikonları tutarlı tasarlanır

## Faz Bitiş Adımları
- [ ] Branch: `faz-5-...` PR açıldı ve birleştirildi
- [ ] Bu dosyadaki tüm kutular işaretlendi
- [ ] `ROADMAP.md` özet tablosu güncellendi
