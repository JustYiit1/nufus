---
description: Nüfus Atlası projesi için Antigravity ekip iş akışı ve kod koruma kuralları
---

# Ekip İş Akışı ve Güvenlik Kuralları

1. **Branch İzolasyonu:** Kullanıcı açıkça istemedikçe doğrudan `main` dalında büyük düzenleme yapma; yeni bir özellik veya tasarım değişikliğinde önce `feat/...` veya `fix/...` dalı oluşturmayı öner veya mevcut çalışma dalında ilerle.
2. **Çakışma Önleme:** `index.html` ve `oyun.html` tek dosya yapısında ve büyük dosyalardır. Düzenleme yaparken yalnızca ilgili bölümü hedefle; ilgisiz CSS/JS bloklarını veya yorumları gereksiz yere yeniden biçimlendirme.
3. **Firebase Güvenliği:** `firebase-config.js` yalnızca istemci tarafı Web API bilgilerini içerir. Sunucu/Admin anahtarlarını veya `.env` dosyalarını asla repoya yazma.
4. **Doğrulama:** Kod değişikliği sonrası değişikliği yerel HTTP sunucusu (`python -m http.server` / `npx serve`) ile kontrol ederek konsol hatası olmadığını doğrula.
