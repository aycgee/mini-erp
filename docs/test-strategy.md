# Test stratejisi

Bu dosya mini-erp'de neyi, nasıl test ettiğimizi anlatır.

## Amaç

Yeni bir şey eklediğimizde daha önce çalışan yerlerin bozulmadığından emin olmak. Testler geçmiyorsa sorun çözülmeden kodu main'e almıyoruz.

## Neyi test ediyoruz

| Alan | Örnek kontroller | Test sayısı |
|---|---|---|
| Ürün ve stok | Ekleme, güncelleme, silme, yetersiz stok, düşük stok listesi | 19 |
| Müşteri ve doğrulama | Kayıt işlemleri, aynı e-posta, geçersiz e-posta ve telefon | 23 |
| Sipariş | Oluşturma, durum güncelleme, iptal, stok düşümü | 19 |
| Tedarikçi | Kayıt işlemleri ve doğrulama | 15 |
| Arayüz | Sayfaların açılması, formlar, rapor | 54 |
| Chatbot | Model bağlantısı, sohbet sayfası, veritabanı sorguları | 51 |
| **Toplam** | | **181** |

## Test türleri

Testlerde fonksiyonlar doğrudan çağrılır, API'ye istek gönderilir ve HTML sayfaları kontrol edilir. Chatbot testleri gerçek yapay zeka modelini çağırmaz.

## Test verisi

Veritabanı kullanan testler geçici bir veritabanı kullanır. Gerçek `mini_erp.db` dosyasındaki kayıtlar değişmez.

## Testleri çalıştırma

Sanal ortam açıkken:

```
python -m pytest
```

Ayrıca her pull request'te ve main'e gelen her değişiklikte GitHub Actions testleri otomatik çalıştırır (`.github/workflows/test.yml`).

## Yeni özellik eklerken

- En az bir başarılı durum ve bir hata durumu test edilir.
- Testler geçici veritabanı kullanır.
- PR açmadan önce tüm testler çalıştırılır.
