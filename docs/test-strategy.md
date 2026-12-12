# Test stratejisi

Bu dosya mini-erp'de neyi, nasıl test ettiğimizi anlatır.

## Amaç

Yeni bir şey eklediğimizde daha önce çalışan yerlerin bozulmadığından emin olmak. Testler geçmiyorsa sorun çözülmeden kodu main'e almıyoruz.

## Neyi test ediyoruz

| Alan | Örnek kontroller | Test sayısı |
|---|---|---|
| Ürün ve stok | Ekleme, güncelleme, silme, yetersiz stok, düşük stok listesi | 14 |
| Müşteri | Ekleme, güncelleme, silme, aynı e-postanın reddedilmesi | 14 |
| Müşteri doğrulama | Geçersiz e-posta ve telefon | 7 |
| Arayüz | Sayfaların açılması, formlar, rapor | 14 |
| **Toplam** | | **49** |

## Test türleri

| Tür | Ne yapıyor | Sayı |
|---|---|---|
| Fonksiyon testi | `stok_dus` fonksiyonunu veritabanıyla birlikte doğrudan çağırır | 2 |
| API testi | İstek gönderip dönen kodu ve veriyi kontrol eder | 33 |
| Arayüz testi | HTML sayfalarını ve formları kontrol eder | 14 |

Testlerimizin çoğu API testi. Uygulama küçük olduğu için asıl riskin istek, doğrulama ve veritabanının birlikte çalışmasında olduğunu düşünüyoruz. Veritabanından bağımsız birim testimiz henüz yok, iş kuralları arttıkça eklenebilir.

## Test verisi

Ürün, müşteri ve arayüz testleri geçici bir veritabanı kullanır. Gerçek `mini_erp.db` dosyasındaki kayıtlar değişmez.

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
