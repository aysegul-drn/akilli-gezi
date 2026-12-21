# Faz 4: Harita ve Rota Motoru (OSRM)

**Durum:** [ ] Başlamadı  
**Önceki faz:** faz-3.md  
**Sonraki faz:** faz-5.md

## Hedef
İnteraktif harita ve OSRM ile rota çizimini sağlamak.

## Görevler
- [ ] OSRM servisini compose'a ekle (örnek bölge verisi)
- [ ] Backend `/routes/plan` endpoint'i: OSRM entegrasyonu (async httpx)
- [ ] Rota sonucunu LineString olarak kaydet
- [ ] Leaflet/Mapbox harita bileşeni
- [ ] Başlangıç/bitiş seçimi, ara durak ekleme
- [ ] Özel marker ikonları
- [ ] Rota sonuçlarının Redis'te önbelleğe alınması
- [ ] Hata durumları: OSRM erişilemez, rota bulunamadı

## Kabul Kriterleri
- [ ] Kullanıcı haritada rota çizebilir ve kaydedebilir
- [ ] Aynı rota ikinci istekte cache'ten gelir

## Bu Fazda 4 İlke Kontrolü
- **Güvenlik:** Koordinat doğrulaması; OSRM isteklerinde timeout ve girdi sınırları
- **Performans ve Hız:** Cache TTL stratejisi; harita bileşeni lazy load / dynamic import
- **Kullanıcı Deneyimi (UX):** Dokunmatik uyumlu harita, net yükleme ve hata durumları
- **Front-End Tasarım Kalitesi:** Marker ve harita kontrolleri marka paletiyle uyumlu

## Faz Bitiş Adımları
- [ ] Branch: `faz-4-...` PR açıldı ve birleştirildi
- [ ] Bu dosyadaki tüm kutular işaretlendi
- [ ] `ROADMAP.md` özet tablosu güncellendi
