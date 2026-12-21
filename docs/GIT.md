# Git Çalışma Düzeni

## Dallar (Branch Stratejisi)
- `main`: her zaman çalışır durumda. Doğrudan commit yapılmaz; yalnızca PR ile birleştirilir.
- Faz dalları: `faz-<N>-<kısa-konu>` (ör. `faz-1-iskelet`, `faz-2-veritabani`).
- Hızlı düzeltme dalları: `fix/<kısa-konu>`, gerekirse `chore/<konu>`.
- Her faz için ayrı branch ve ayrı PR açılır.

## Conventional Commits
Commit mesajı biçimi: `<tür>(<kapsam>): <kısa açıklama>`

| Tür | Kullanım |
|---|---|
| `feat` | Yeni özellik |
| `fix` | Hata düzeltmesi |
| `docs` | Yalnızca dokümantasyon |
| `refactor` | Davranış değiştirmeyen kod düzenlemesi |
| `test` | Test ekleme / düzeltme |
| `chore` | Bakım, bağımlılık, yapılandırma |
| `ci` | GitHub Actions ve CI yapılandırması |
| `build` | Docker, derleme sistemi |
| `perf` | Performans iyileştirmesi |
| `security` | Güvenlik sertleştirmesi |

Örnekler:
- `feat(backend): /health uç noktası eklendi`
- `build(frontend): non-root çok aşamalı Dockerfile`
- `docs(roadmap): faz 1 tamamlandı`

Kırıcı değişiklikler için tür sonrasına `!` eklenir: `feat(api)!: yanıt biçimi değişti`.

## Pull Request Kuralları
- PR açıklaması: ne değişti, neden, nasıl test edildi.
- PR birleştirilmeden önce **CI yeşil** olmalıdır (backend, frontend, docker).
- Birleştirme yöntemi: **Squash and merge** (main geçmişi faz başına tek commit olur).
- Yeni endpoint içeren PR'lar: yetkilendirme, girdi doğrulama ve rate limit değerlendirmesi notu içerir (bkz. `.cursor/rules/01-guvenlik.mdc`).

## Yerel Kalite Kontrolleri
```bash
pip install pre-commit
pre-commit install            # her commit öncesi çalışır
pre-commit run --all-files    # tüm dosyalar üzerinde
```

## Gizli Bilgiler
- `.env` dosyası asla commit edilmez; yalnızca `.env.example` tutulur.
- Bir secret yanlışlıkla commit edildiyse: değeri hemen iptal edin/döndürün; yalnızca dosyayı silmek yetmez.
