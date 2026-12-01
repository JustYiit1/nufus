# Nüfus Atlası & Şehir Kurucu

Türkiye nüfus verilerini görselleştiren **Nüfus Atlası** (`index.html`) ve nüfus temelli **Şehir Kurucu** (`oyun.html`) web uygulaması.

## Dosya Yapısı

- `index.html` — Nüfus Atlası ana arayüzü
- `oyun.html` — Şehir Kurucu mini oyunu
- `baglan.js` — Firestore REST API, IndexedDB önbellek ve yerel veri yükleyicisi
- `firebase-config.js` — Firebase `projectId` ve Web `apiKey` ayarı
- `AGENTS.md` ve `.agents/rules/` — İki geliştiricinin Antigravity ajanlarını aynı kurallarda hizalayan ortak yapılandırma

## Yerelde Çalıştırma

Tarayıcıda yerel HTTP sunucusuyla açmanız önerilir:

```bash
# Python ile
python -m http.server 8080

# veya Node.js ile
npx serve .
```

Ardından tarayıcıda `http://localhost:8080` adresine gidin.

## Arkadaşla Ortak Çalışma Akışı

1. **Projeyi Klonlama (Arkadaşın için):**
   ```bash
   git clone https://github.com/JustYiit1/nufus.git
   cd nufus
   ```
   Ardından bu klasörü Antigravity'de proje (workspace) olarak açın. `AGENTS.md` ve `.agents/rules/` otomatik olarak yüklenir.

2. **Yeni Özellik / Değişiklik Yapma:**
   ```bash
   git checkout main
   git pull origin main
   git checkout -b feat/yeni-tasarim
   ```

3. **Değişiklikleri Gönderme & PR Açma:**
   ```bash
   git add .
   git commit -m "feat: yeni arayuz duzenlemesi"
   git push -u origin feat/yeni-tasarim
   ```
   GitHub üzerinden `main` dalına Pull Request açıp birbirinizin değişikliklerini inceleyerek birleştirin.

## Firebase Notu

`firebase-config.js` şu anda devralınan projenin `projectId` (`tuikaksoy`) ayarını kullanır. Kendi veritabanınızı ve yazma kurallarınızı yönetmek istediğinizde `firebase-config.js` içindeki `projectId` ve `apiKey` değerlerini kendi Firebase projenizle güncelleyebilirsiniz.
