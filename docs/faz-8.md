# Faz 8: Harici Entegrasyonlar: Otel, Araç Kiralama, GTFS/İETT

**Durum:** [ ] Başlamadı  
**Önceki faz:** faz-7.md  
**Sonraki faz:** faz-9.md

## Hedef
Konaklama, kiralama ve toplu taşıma verisini tek rotada birleştirmek.

## Görevler
- [ ] Adaptör deseni: ortak `Provider` arayüzü
- [ ] Otel arama adaptörü (örnek/mock + gerçek sağlayıcı)
- [ ] Araç kiralama ofisleri adaptörü
- [ ] GTFS / İETT sefer verisi içe aktarma
- [ ] Rota üzerinde toplu taşıma seçeneklerini gösterme
- [ ] Sağlayıcı hatalarına karşı timeout, retry, circuit breaker
- [ ] Sağlayıcı yanıtlarının cache'lenmesi
- [ ] Tek ekranda birleşik sonuç görünümü

## Kabul Kriterleri
- [ ] Bir sağlayıcı çökse bile uygulama çalışmaya devam eder
- [ ] Sonuçlar tek rota ekranında birleşir

## Bu Fazda 4 İlke Kontrolü
- **Güvenlik:** Dış API anahtarları gizli; dış veri doğrulanır ve sanitize edilir
- **Performans ve Hız:** Paralel (asyncio.gather) istekler, timeout, cache
- **Kullanıcı Deneyimi (UX):** Sağlayıcı hatasında anlaşılır alternatif mesaj
- **Front-End Tasarım Kalitesi:** Birleşik sonuç kartları tutarlı ve okunabilir

## Faz Bitiş Adımları
- [ ] Branch: `faz-8-...` PR açıldı ve birleştirildi
- [ ] Bu dosyadaki tüm kutular işaretlendi
- [ ] `ROADMAP.md` özet tablosu güncellendi
