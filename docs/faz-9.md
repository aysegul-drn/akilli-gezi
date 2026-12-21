# Faz 9: Güvenlik Sertleştirme (Nginx, WAF, CSP, TLS)

**Durum:** [ ] Başlamadı  
**Önceki faz:** faz-8.md  
**Sonraki faz:** faz-10.md

## Hedef
Üretim düzeyi güvenlik katmanını tamamlamak.

## Görevler
- [ ] Nginx reverse proxy yapılandırması
- [ ] WAF kuralları (ModSecurity/OWASP CRS veya eşdeğeri)
- [ ] CSP, HSTS, X-Frame-Options, Referrer-Policy başlıkları
- [ ] SSL/TLS (Let's Encrypt veya geliştirme sertifikası)
- [ ] Bağımlılık taraması (pip-audit, npm audit, Trivy)
- [ ] OWASP Top 10 kontrol listesi ve bulguların kapatılması
- [ ] Loglama ve izleme temeli
- [ ] Yedekleme ve geri yükleme prosedürü

## Kabul Kriterleri
- [ ] Güvenlik başlıkları tarayıcı testinden geçer
- [ ] Kritik/yüksek zafiyet kalmaz

## Bu Fazda 4 İlke Kontrolü
- **Güvenlik:** Bu fazın ana ilkesi: katmanlı savunma, en az yetki, CVE taraması
- **Performans ve Hız:** Nginx gzip/brotli, HTTP/2, statik varlık cache
- **Kullanıcı Deneyimi (UX):** CSP'nin harita/ses kaynaklarını bozmadığı doğrulanır
- **Front-End Tasarım Kalitesi:** CSP'ye uyumlu stil ve font kullanımı

## Faz Bitiş Adımları
- [ ] Branch: `faz-9-...` PR açıldı ve birleştirildi
- [ ] Bu dosyadaki tüm kutular işaretlendi
- [ ] `ROADMAP.md` özet tablosu güncellendi
