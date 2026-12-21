# Faz 6: Sesli Rehber Üretimi (TTS, Celery, MinIO/S3)

**Durum:** [ ] Başlamadı  
**Önceki faz:** faz-5.md  
**Sonraki faz:** faz-7.md

## Hedef
Durak metinlerinden çok dilli ses dosyaları üretmek.

## Görevler
- [ ] TTS adaptör arayüzü (OpenAI TTS ve Edge-TTS uygulamaları)
- [ ] Celery worker + Redis broker
- [ ] Durak metninden asenkron ses üretimi görevi
- [ ] Üretim durumu takibi (pending/processing/done/failed)
- [ ] MinIO/S3 bucket ve yükleme servisi
- [ ] Dil ve ses seçimi (TR, EN, ...)
- [ ] Yeniden deneme ve hata yönetimi
- [ ] İçerik değişince ses yeniden üretimi (hash kontrolü)

## Kabul Kriterleri
- [ ] Durak oluşturulunca ses arka planda üretilir ve depolanır
- [ ] Başarısız görevler tekrar denenir ve loglanır

## Bu Fazda 4 İlke Kontrolü
- **Güvenlik:** API anahtarları env'de; bucket private, imzalı URL; metin uzunluk sınırı
- **Performans ve Hız:** Ağır işler Celery'de; aynı metin için tekrar üretim yok
- **Kullanıcı Deneyimi (UX):** Üretim durumu kullanıcıya gösterilir
- **Front-End Tasarım Kalitesi:** Durum rozetleri ve ilerleme göstergesi

## Faz Bitiş Adımları
- [ ] Branch: `faz-6-...` PR açıldı ve birleştirildi
- [ ] Bu dosyadaki tüm kutular işaretlendi
- [ ] `ROADMAP.md` özet tablosu güncellendi
