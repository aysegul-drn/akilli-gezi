# Faz 7: Audio Player ve HTTP Range Streaming

**Durum:** [ ] Başlamadı  
**Önceki faz:** faz-6.md  
**Sonraki faz:** faz-8.md

## Hedef
Kesintisiz, çok dilli ses oynatma deneyimini sunmak.

## Görevler
- [ ] Backend: HTTP Range (206 Partial Content) destekli akış endpoint'i
- [ ] Özel Audio Player bileşeni (oynat/duraklat, ileri-geri, hız, ilerleme)
- [ ] Dil seçici
- [ ] Durağa yaklaşınca otomatik önerme (isteğe bağlı)
- [ ] Arabelleğe alma (buffering) göstergesi
- [ ] Klavye ve ekran okuyucu desteği
- [ ] Düşük bant genişliğinde ön yükleme stratejisi
- [ ] Oynatma konumunu hatırlama

## Kabul Kriterleri
- [ ] Ses dosyasının ortasına atlama (seek) çalışır
- [ ] Yavaş bağlantıda takılma minimumdur

## Bu Fazda 4 İlke Kontrolü
- **Güvenlik:** Erişim yetkisi kontrolü; Range başlığı doğrulaması
- **Performans ve Hız:** Ana ilke: Range desteği, doğru cache başlıkları, `preload` ayarı
- **Kullanıcı Deneyimi (UX):** Ana ilke: erişilebilirlik (ARIA, klavye), net buffering durumu
- **Front-End Tasarım Kalitesi:** Player tasarımı marka paletiyle; mobilde büyük dokunma alanları

## Faz Bitiş Adımları
- [ ] Branch: `faz-7-...` PR açıldı ve birleştirildi
- [ ] Bu dosyadaki tüm kutular işaretlendi
- [ ] `ROADMAP.md` özet tablosu güncellendi
