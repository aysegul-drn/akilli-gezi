# Faz 3: Kimlik Doğrulama ve Oturum Güvenliği

**Durum:** [~] Kod yazıldı ve yerelde doğrulandı; PR açılması ve CI doğrulaması bekliyor  
**Önceki faz:** faz-2.md  
**Sonraki faz:** faz-4.md

## Hedef
Güvenli kayıt, giriş ve oturum yönetimini kurmak.

## Görevler
- [x] Argon2id ile şifre hashleme
- [x] JWT: HttpOnly + Secure + SameSite cookie
- [x] CSRF koruması (double-submit, `X-CSRF-Token`)
- [x] E-posta doğrulama (RFC 5322) ve telefon doğrulama (E.164)
- [x] XSS önleyici input sanitization
- [x] Redis tabanlı rate limiting (login, register)
- [x] Zod + React Hook Form ile istemci doğrulaması
- [x] Giriş/kayıt/çıkış sayfaları

## Kabul Kriterleri
- [x] Hatalı giriş denemeleri limitlenir (e-posta başına 5 hatalı deneme / 15 dk; IP başına 30 giriş / 15 dk)
- [x] Token JS tarafından okunamaz (HttpOnly)
- [x] Doğrulama hem istemcide hem sunucuda çalışır

### Yerel doğrulama (geçti)
- Backend: `ruff check`, `black --check` temiz. `pytest`: 108 geçti (birim + API + PostgreSQL entegrasyonu; `TEST_DATABASE_URL` ile yerel PostgreSQL 16.9 + PostGIS üzerinde).
- Migrasyon 0002: `upgrade head` → `alembic check` ("No new upgrade operations") → `downgrade -1` → `upgrade head` döngüsü başarılı.
- HTTP katmanı testleri: çerez bayrakları (`HttpOnly`, `Secure`, `SameSite=lax`), CSRF reddi, 422 yanıtında şifrenin yankılanmaması, hız sınırı (429), iptal edilen token'ın reddi.
- Uçtan uca (tarayıcı): kayıt → `/hesap` (ad `<b>` etiketi temizlenmiş olarak görünüyor) → çıkış → hatalı şifre (genel hata) → doğru şifreyle giriş. `access_token` `document.cookie` içinde görünmüyor.
- Frontend: `typecheck`, `lint` (`--max-warnings=0`), `format:check`, `build` geçti.

### Notlar ve Açık Kararlar
- **Redis gerçek sunucuda test edilmedi:** Bu makinede Redis kurulu değil. Birim testleri `fakeredis` ile, uçtan uca denemede `fakeredis` TCP sunucusu ile çalıştırıldı. Docker ile `docker compose up` ve CI'da gerçek Redis doğrulaması PR'da yapılmalı.
- **Redis erişilemezse fail-closed:** Rate limit ve token iptal listesi Redis'e bağlı olduğundan, Redis yoksa kimlik uçları `503 service_unavailable` döner.
- **Hesap numaralandırma:** Aynı e-posta ile kayıt, genel `registration_failed` hatası döner. Tam koruma için e-posta doğrulaması gerekir; bu faz kapsamı dışında bırakıldı.
- **Hesap kilitleme trade-off'u:** Kilit e-posta bazlı olduğundan, bir saldırgan başka bir kullanıcının hesabını 15 dakika kilitleyebilir. Bu, şifre tahmin saldırısına karşı bilinçli bir tercihtir.
- **Ters proxy ve IP:** Rate limit `request.client.host` kullanır. Nginx arkasında `X-Forwarded-For` yalnızca güvenilir proxy listesiyle işlenmeli (Faz 9).
- **CSRF çerezi:** `csrf_token` JS tarafından okunabilmek için HttpOnly değildir; tek başına yetki taşımaz. Oturum çerezi (`access_token`) HttpOnly'dir.
- **Çıkış ve iptal:** JWT durumsuzdur; çıkışta `jti` Redis'te token'ın kalan ömrü kadar iptal listesine alınır.
- **Mevcut kullanıcılar:** Migrasyon 0002, `password_hash` için geçici boş varsayılan kullanır; bu hash hiçbir şifreyle eşleşmez, yani eski kullanıcılar yeniden kayıt olmalıdır. Seed verisinde kullanıcı yoktur.
- **Üretim güvenliği:** `APP_ENV=production` iken `JWT_SECRET` en az 32 karakter olmalı, `change-me` ile başlamamalı ve `COOKIE_SECURE=true` olmalıdır; aksi halde uygulama başlamaz.
- **Koyu tema:** Değerlendirildi; Faz 3'te yalnızca açık tema uygulandı. Hata metni (`earth` üzerine krem) için kontrast hesabı yaklaşık 5.4:1 (WCAG AA metin eşiği 4.5:1); tam bir kontrast denetimi Faz 10'da yapılmalı.
- **Dosya konumu:** Bu dosya `docs/` altında, ancak `ROADMAP.md` faz dosyalarını `roadmap/` altında gösteriyor. Tutarlılık için birini seçin (Faz 1'de de not edilmişti).

## Bu Fazda 4 İlke Kontrolü
- **Güvenlik:** OWASP A01/A02/A07 odaklı: Argon2id (OWASP parametreleri, bellek 64 MiB); JWT HS256, `typ`/`exp`/`jti` doğrulaması, `alg=none` reddi; CSRF double-submit; hesap numaralandırma önleme (zamanlama dahil, sahte Argon2 doğrulaması); genel hata kodları; şifre yanıtlarda ve 422 hatalarında yankılanmaz; `Cache-Control: no-store`; CORS yalnızca açık kaynak listesi ile.
- **Performans ve Hız:** Argon2 `asyncio.to_thread` ile olay döngüsü dışında çalışır; şifre üst sınırı 128 karakter (DoS önleme); rate limit sayaçları Redis'te sabit pencere (`INCR` + `EXPIRE NX`); Redis zaman aşımları 2 sn.
- **Kullanıcı Deneyimi (UX):** Alan bazlı anlık doğrulama (`onTouched`); şifre gücü göstergesi; yükleme durumları (düğme `aria-busy`, hesap iskeleti); hata durumları ve "tekrar dene" aksiyonu; tüm metinler `tr.ts` içinde; hata kodları Türkçe mesajlara çevrilir.
- **Front-End Tasarım Kalitesi:** Yalnızca marka token'ları (`forest`, `earth`, `leaf`, `cream`); tekrar eden parçalar `Button`, `TextField`, `Card`, `PasswordStrength` bileşenleri; `dangerouslySetInnerHTML` yok; `any` yok; etiketler ve ARIA (`aria-invalid`, `aria-describedby`, `role="alert"`) bağlı.

## Faz Bitiş Adımları
- [x] Branch: `faz-3-kimlik-dogrulama` oluşturuldu ve değişiklikler commit'lendi
- [ ] PR açıldı ve birleştirildi (CI yeşil olmalı)
- [x] Bu dosyadaki tüm kutular işaretlendi (PR adımı hariç)
- [x] `ROADMAP.md` özet tablosu güncellendi
