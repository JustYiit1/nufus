# Nüfus Atlası — Proje ve Ekip Kuralları

Bu dosya, projede çalışan tüm geliştiricilerin ve Antigravity ajanlarının aynı standartlarla ilerlemesi için oluşturulmuştur.

## 1. Proje Özeti
- **Tür:** Statik / İstemci taraflı web uygulaması (Vanilla HTML + CSS + JavaScript) ve Firebase Firestore entegrasyonu.
- **Ana Dosyalar:**
  - `index.html`: Nüfus Atlası ana sayfası (harita, grafikler, nüfus piramidi ve veri görselleştirme).
  - `oyun.html`: Şehir Kurucu mini oyunu.
  - `baglan.js`: Firestore REST API + IndexedDB önbellek + yerel `.js` yedek veri yükleyicisi (`window.BAGLAN`).
  - `firebase-config.js`: Firebase `projectId` ve Web `apiKey` yapılandırması (`window.FIREBASE_AYAR`).

## 2. Ortak Çalışma (Git) Kuralları
- **`main` dalına doğrudan commit/push atmayın.** Her özellik veya düzeltme için yeni bir dal (branch) açın:
  - `feat/<ozellik-adi>` (yeni özellik)
  - `fix/<hata-adi>` (hata düzeltmesi)
  - `style/<tasarim-degisikligi>` (arayüz/tema özelleştirmeleri)
- Çalışmaya başlamadan önce mutlaka `git checkout main && git pull origin main` ile güncel kalın.
- Aynı anda iki kişi `index.html` veya `oyun.html` üzerinde büyük değişiklik yapacaksa, öncesinde görevleri bölüşün; değişiklikleri küçük ve anlaşılır Pull Request'ler (PR) halinde birleştirin.

## 3. Geliştirme ve Test Standartları
- Dosyaları doğrudan `file://` ile açmak yerine yerel bir HTTP sunucusu üzerinden test edin (ör. `python -m http.server 8080` veya `npx serve .`).
- `window.BAGLAN` ve `window.FIREBASE_AYAR` arayüzlerini bozmayın; yeni veri katmanları eklenirse geriye dönük uyumluluğu koruyun.
- Gizli anahtarları (`.env`, Firebase Admin Service Account JSON vb.) **kesinlikle** repoya eklemeyin.
- Arayüz metinlerini doğal, tutarlı ve anlaşılır Türkçe ile yazın.
