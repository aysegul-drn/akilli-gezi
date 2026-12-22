# Faz 6: Sesli Rehber Üretimi (TTS, Celery, MinIO/S3)

**Durum:** [x] Tamamlandı  
**Önceki faz:** faz-5.md  
**Sonraki faz:** faz-7.md

## Hedef
Durak metinlerinden çok dilli ses dosyaları üretmek.

## Görevler
- [x] TTS adaptör arayüzü (OpenAI TTS ve Edge-TTS uygulamaları)
- [x] Celery worker + Redis broker
- [x] Durak metninden asenkron ses üretimi görevi
- [x] Üretim durumu takibi (pending/processing/done/failed)
- [x] MinIO/S3 bucket ve yükleme servisi
- [x] Dil ve ses seçimi (TR, EN, ...)
- [x] Yeniden deneme ve hata yönetimi
- [x] İçerik değişince ses yeniden üretimi (hash kontrolü)

## Kabul Kriterleri
- [x] Durak oluşturulunca ses arka planda üretilir ve depolanır
- [x] Başarısız görevler tekrar denenir ve loglanır

## Bu Fazda 4 İlke Kontrolü
- **Güvenlik:** API anahtarları env'de; bucket private, imzalı URL; metin uzunluk sınırı
- **Performans ve Hız:** Ağır işler Celery'de; aynı metin için tekrar üretim yok
- **Kullanıcı Deneyimi (UX):** Üretim durumu kullanıcıya gösterilir
- **Front-End Tasarım Kalitesi:** Durum rozetleri ve ilerleme göstergesi

## Faz Bitiş Adımları
- [x] Branch: `faz-6-sesli-rehber-tts` commit'lendi
- [x] Bu dosyadaki tüm kutular işaretlendi
- [x] `ROADMAP.md` özet tablosu güncellendi
