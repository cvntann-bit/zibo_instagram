# Zibo Bot — GitHub Actions kurulumu (bilgisayar kapalıyken paylaşım)

GitHub her gün **20:07** ve **02:07**'de (İstanbul) botu kendi sunucusunda çalıştırır,
kuyruktaki sıradaki postu Instagram'a atar ve `state.json`'u depoya geri kaydeder.

## 1. Depoyu oluştur (bir kez)
1. github.com → **New repository** → ad: `zibo-instagram` → **Private** → Create.
2. GitHub Desktop → File → **Add local repository** → bu klasörü seç → "create a repository" de.
3. Postları bu klasöre koy:
   - `ZiboBot_Uygulama\posts\` içindeki her şeyi → bu klasördeki `posts\` içine
   - `ZiboBot_Uygulama\posts.json` ve varsa `state.json` → bu klasörün köküne
   - İstersen `ZiboBot.exe`'yi de buraya taşı: aynı postları görür, düzenleme ve 🔍 Tara için kullanırsın.
4. GitHub Desktop → **Commit** → **Publish repository** (Private kalsın).

`.env` dosyan `.gitignore` sayesinde depoya **gitmez**. Anahtarlar yalnızca 2. adımdaki Secrets'ta durur.

## 2. Anahtarları ekle (Secrets)
Depo sayfası → **Settings → Secrets and variables → Actions → New repository secret**. Dört tane:

| Ad | Değer |
|---|---|
| `ANTHROPIC_API_KEY` | Claude API anahtarın |
| `IMGBB_API_KEY` | imgbb anahtarın |
| `IG_ACCESS_TOKEN` | `IG...` ile başlayan Instagram tokenın |
| `IG_USER_ID` | ZiboBot'un test sonrası doldurduğu sayısal ID |

## 3. Dene
Depo → **Actions** → "Zibo Instagram paylaşımı" → **Run workflow**. 1–2 dk sonra post Instagram'da olmalı.
Telefondaki GitHub uygulamasından da aynı butonla istediğin an paylaşabilirsin.

## Günlük kullanım
- **Yeni post eklemek:** önce GitHub Desktop'ta **Pull** (bot `state.json`'u güncelliyor) → fotoğrafları `posts\`'a at →
  ZiboBot'ta 🔍 Tara (açıklamaları gözden geçir) → **Commit + Push**. Tara'yı atlarsan açıklamayı bot paylaşırken kendisi üretir.
- **ZiboBot'ta ▶ Botu başlat'a BASMA.** Hem bilgisayar hem GitHub paylaşırsa aynı post iki kez gidebilir. Bilgisayarda sadece Tara/düzenleme yap.
- **Saatleri değiştirmek:** `.github/workflows/instagram.yml` içindeki `cron` satırları (UTC: İstanbul saatinden 3 çıkar).
- **Hata olursa** GitHub sana e-posta atar; Actions sekmesinde kırmızı çalıştırmaya tıklayıp logu görürsün.
- **Instagram tokenı 60 günde biter** ama aşağıdaki otomatik yenileme kuruluysa her pazartesi uzatılır, elle bir şey yapman gerekmez.
  Süresi yine de dolarsa (örn. iş haftalarca kırmızı kaldıysa): Meta panelinden yeni token al → Secrets'taki `IG_ACCESS_TOKEN`'ı güncelle.

## Token otomatik yenileme (bir kez kurulur)
`.github/workflows/refresh-token.yml` her pazartesi 09:23'te (İstanbul) tokenı yeniler ve `IG_ACCESS_TOKEN` secret'ını kendisi günceller.
GitHub'ın kendi iş anahtarı secret yazamadığı için bir kez kişisel anahtar vermen gerekir:

1. github.com → sağ üst profil → **Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token**.
2. Ad: `zibo-instagram-secrets`, Expiration: istediğin kadar uzun (süresi dolunca bu iş kırmızı olur, yenilersin).
3. **Repository access → Only select repositories → `zibo_instagram`**.
4. **Permissions → Repository permissions → Secrets: Read and write** (başka izin gerekmez) → Generate → anahtarı kopyala.
5. Bu depo → Settings → Secrets and variables → Actions → New repository secret → ad `SECRETS_PAT`, değer = kopyaladığın anahtar.
6. Actions → "Instagram token yenile" → **Run workflow** → yeşil olmalı, logda "Token yenilendi, yeni süre: 60 gün".

Not: Yenileme yalnız süresi **dolmamış** ve en az 24 saatlik tokenda çalışır. Yeni token koyduğun gün değil, ertesi gün dene.

## Maliyet
Özel depoda ayda 2.000 dakika ücretsiz; her çalıştırma ~1 dakika → ayda ~60 dakika. Ücretsiz sınırın çok altında.
