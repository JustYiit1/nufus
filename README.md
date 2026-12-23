# Türkiye Nüfus Atlası ve Demografik Kent Simülasyonu

Türkiye'nin 81 iline ait resmi demografik göstergelerin mekânsal ve zamansal olarak incelenmesini, göstergeler arası istatistiksel ilişkilerin hesaplanmasını ve 2035 yılına yönelik nüfus projeksiyonlarının etkileşimli biçimde görselleştirilmesini sağlayan araştırma ve eğitim platformu.

## Proje Amacı ve Kapsamı

Bu çalışma, Türkiye İstatistik Kurumu (TÜİK) tarafından yayımlanan il düzeyindeki nüfus, hanehalkı, hayati istatistikler, doğum yeri, iç ve uluslararası göç, eğitim ve bina-konut verilerini tek bir istemci taraflı web arayüzünde birleştirir. Platform iki ana bileşenden oluşur:

- **Nüfus Atlası (`index.html`):** Veri gezgini, il karnesi, iki değişkenli korelasyon ve regresyon incelemesi, 2035 nüfus projeksiyonu, etkileşimli harita/piramit görünümü ve yöntem-kaynakça bölümü.
- **Şehir Kurucu (`oyun.html`):** Gerçek 2025 TÜİK yaş-cinsiyet piramidi verileriyle çalışan, demografik yaşlanma, göç ve afet senaryolarını deneyimlemeye yönelik 3B kent simülasyonu.

## Veri Kaynakları

- **TÜİK Adrese Dayalı Nüfus Kayıt Sistemi (ADNKS):** 2007–2025
- **TÜİK Genel Nüfus Sayımları:** 1927–2000
- **TÜİK Nüfus İstatistikleri Portalı (NİP):** Hayati istatistikler (doğum, ölüm, evlenme, boşanma), doğum yeri, iç göç, uluslararası göç ve il düzeyinde okuryazarlık serileri
- **TÜİK Bina ve Konut Nitelikleri Araştırması (BKNA):** 2021

## Yöntem Özeti

- **Mekânsal Görselleştirme:** 81 il düzeyinde koroplet SVG haritalama; nüfus büyüklüğü için logaritmik, oran ve hız göstergeleri için doğrusal renk ölçeklemesi kullanılır.
- **İstatistiksel İlişki Analizi:** İki gösterge arasındaki ilişki Pearson korelasyon katsayısı ($r$) ve en küçük kareler doğrusal regresyon doğrusu ile hesaplanır.
- **2035 Nüfus Projeksiyonu:** Her il için 2015–2020 başlangıçlı geriye dönük doğrulama (backtesting) yapılarak ortalama mutlak yüzde hatası (MAPE) en düşük model seçilir ve belirsizlik aralığı çizilir. Yaş-cinsiyet yapısı 5'er yıllık kohort ilerletme yöntemiyle hesaplanır.
- **Simülasyon Modeli:** Şehir Kurucu, seçilen ilin 2025 gerçek yaş piramidi üzerine yaşa özel ölümlülük, doğurganlık ağırlıkları ve iç göç esnekliği varsayımlarıyla yıllık projeksiyon üretir.

## Proje Yapısı

- `index.html` — Nüfus Atlası ana uygulaması (haritalar, grafikler, projeksiyon ve yöntem)
- `oyun.html` — Şehir Kurucu etkileşimli demografik simülasyonu
- `harita.js` — Türkiye 81 il vektör harita verisi (GeoJSON türevi SVG yolları)
- `baglan.js` — Firestore REST API, IndexedDB önbellek ve yerel veri yükleyicisi
- `firebase-config.js` — İstemci tarafı Firebase bağlantı yapılandırması
- `data/` — TÜİK Nüfus İstatistikleri Portalı'ndan derlenen tablo paketleri ve katalog eki
- `scripts/nip_verileri_cek.py` — `nip.tuik.gov.tr` verilerini çekip `data/` formatına dönüştüren Python betiği

## Yerelde Çalıştırma

Dosyalar statik HTTP sunucusu üzerinden açılmalıdır:

```bash
# Python ile
python -m http.server 8080

# veya Node.js ile
npx serve .
```

Ardından tarayıcıda `http://localhost:8080` adresine gidilebilir.
