# Faz 3: Kimlik Doğrulama ve Oturum Güvenliği

**Durum:** [ ] Başlamadı  
**Önceki faz:** faz-2.md  
**Sonraki faz:** faz-4.md

## Hedef
Güvenli kayıt, giriş ve oturum yönetimini kurmak.

## Görevler
- [ ] Argon2id ile şifre hashleme
- [ ] JWT: HttpOnly + Secure + SameSite cookie
- [ ] CSRF koruması (double-submit veya token)
- [ ] E-posta doğrulama (RFC 5322) ve telefon doğrulama (E.164)
- [ ] XSS önleyici input sanitization
- [ ] Redis tabanlı rate limiting (login, register)
- [ ] Zod + React Hook Form ile istemci doğrulaması
- [ ] Giriş/kayıt/çıkış sayfaları

## Kabul Kriterleri
- [ ] Hatalı giriş denemeleri limitlenir
- [ ] Token JS tarafından okunamaz (HttpOnly)
- [ ] Doğrulama hem istemcide hem sunucuda çalışır

## Bu Fazda 4 İlke Kontrolü
- **Güvenlik:** Bu fazın ana ilkesi: OWASP A01/A02/A07; hesap numaralandırma (enumeration) önleme; genel hata mesajları
- **Performans ve Hız:** Argon2id parametreleri performansla dengelenir; rate limit Redis'te
- **Kullanıcı Deneyimi (UX):** Anlaşılır form hataları, şifre gücü göstergesi, yükleme durumları
- **Front-End Tasarım Kalitesi:** Doğa temalı, tutarlı form bileşenleri

## Faz Bitiş Adımları
- [ ] Branch: `faz-3-...` PR açıldı ve birleştirildi
- [ ] Bu dosyadaki tüm kutular işaretlendi
- [ ] `ROADMAP.md` özet tablosu güncellendi
