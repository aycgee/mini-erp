# mini-erp

![Testler](https://github.com/aycgee/mini-erp/actions/workflows/test.yml/badge.svg)

Küçük işletmelerin stok, sipariş ve müşteri kayıtlarını tek yerden tutabileceği basit bir ERP uygulaması. Python, FastAPI ve SQLite kullanıyoruz. Üniversitedeki dönem projemiz olarak grupça geliştiriyoruz.

## Amaç ve vizyon

Amacımız küçük bir işletmenin temel kayıtlarını sade bir uygulamada toplamak. İleride bir chatbot ile "kaç kalem kaldı?" gibi doğal dille soru sorup stok bilgisi alınabilmesini istiyoruz.

## Ekip ve görev dağılımı

| Kişi | Sorumluluk | Durum |
|---|---|---|
| Aycan Genç | Proje altyapısı (iskelet, veritabanı, CI) ve stok modülü | Tamamlandı |
| Beyza Özen | Müşteri modülü | Tamamlandı |
| Sude Akgün | Sipariş modülü | Tamamlandı |
| Selin Damla Akarca | Arayüz ve raporlama | Tamamlandı |
| Neslihan Şahan | Tedarikçi modülü | Tamamlandı |

SonarQube kalite testi ve chatbot entegrasyonu ekip içinde ayrıca paylaştırılacak.

## Yapay zeka kullanımı

| Alan | Kullanılan araç |
|---|---|
| Proje iskeleti (FastAPI) | GitHub Copilot |
| Stok modülü | Claude, GitHub Copilot |
| Veritabanı bağlantısı | Claude |
| Stok testleri | Claude |
| Müşteri modülü ve veritabanına geçişi | Claude |
| CI hattı | Claude |
| Kod inceleme ve hata ayıklama | Claude, GitHub Copilot |
| README düzenleme | Claude |
| Arayüz ve raporlama | Gemini, Claude, GitHub Copilot |
| Sipariş modülü ve testleri | Gemini |
| Tedarikçi modülü ve testleri | Claude |

Yapay zekanın önerdiği kodlar çalıştırılıp testlerle doğrulandı, anlaşılmayan yerler sorularak öğrenildi.

## Testler ve kalite

| Test dosyası | Kapsam | Test sayısı |
|---|---|---|
| `test_urunler.py` | Ürün ve stok işlemleri | 19 |
| `test_musteri.py`, `test_musteri_dogrulama.py` | Müşteri işlemleri ve doğrulama | 23 |
| `test_arayuz.py` | Arayüz, raporlama, sipariş, tedarikçi, stok ve düzenleme sayfaları | 54 |
| `test_siparisler.py` | Sipariş işlemleri, stok düşümü ve silme engeli | 19 |
| `test_tedarikci.py` | Tedarikçi işlemleri ve doğrulama | 14 |
| **Toplam** | | **129** |

Ayrıntılar için [test stratejisi](docs/test-strategy.md).

**SonarQube:** Henüz taranmadı, sonuç buraya eklenecek.

Testleri çalıştırmak için (sanal ortam açıkken):

```
python -m pytest
```

## CI hattı

```mermaid
flowchart LR
    A[Pull request veya main'e kod] --> B[GitHub Actions]
    B --> C[Paketler kurulur]
    C --> D[Testler çalışır]
    D --> E[Yeşil tik veya kırmızı çarpı]
```

Ayar dosyası: `.github/workflows/test.yml`

## Modüller

### Ürün ve stok

| İstek | Ne yapar |
|---|---|
| `POST /urunler/` | Ürün ekler (ad, fiyat, stok adedi). Aynı isimde ürün varsa `409` |
| `GET /urunler/` | Ürünleri listeler |
| `GET /urunler/{id}` | Tek ürün getirir, yoksa `404` |
| `PUT /urunler/{id}` | Ürünü günceller (id değişmez) |
| `DELETE /urunler/{id}` | Ürünü siler. Siparişi olan ürün silinemez, `409` |
| `POST /urunler/{id}/stok` | Stok girişi (pozitif) veya çıkışı (negatif), yetmezse `400` |
| `GET /urunler/dusuk-stok?esik=5` | Stoğu azalan ürünleri listeler |
| `GET /urunler/{id}/hareketler` | Ürünün stok giriş ve çıkış geçmişini listeler |

Ürünler SQLite'ta tutuluyor. Aynı isim kontrolü güncellemede de geçerli. Fiyat, stok ve miktar en fazla 1 milyar olabilir. Sipariş ve iptaller dahil tüm stok değişiklikleri geçmişe kaydedilir. Sipariş modülü stok düşmek için `stok_dus` fonksiyonunu kullanabilir.

### Müşteri

| İstek | Ne yapar |
|---|---|
| `POST /musteriler/` | Müşteri ekler (ad, telefon, e-posta, adres). Adres boş olabilir, aynı e-posta için `409`. Telefon 10-11 haneli rakam, e-posta geçerli olmalı, değilse `422` |
| `GET /musteriler/` | Müşterileri listeler |
| `GET /musteriler/{id}` | Tek müşteri getirir, yoksa `404` |
| `PUT /musteriler/{id}` | Müşteriyi günceller (id değişmez) |
| `DELETE /musteriler/{id}` | Müşteriyi siler. Siparişi olan müşteri silinemez, `409`. Silinen id tekrar kullanılmaz, çünkü sipariş modülü bu id'yi kullanacak |

Müşteriler SQLite'ta tutuluyor. Aynı e-postanın tekrar eklenmesini veritabanındaki `UNIQUE` kısıtı da engelliyor, silinen id'nin tekrar kullanılmaması `AUTOINCREMENT` ile sağlanıyor. Veri erişimi `app/routers/musteri.py` içindeki fonksiyonlarda (`kayit_ekle`, `kayitlari_listele`, `id_ile_getir` gibi) toplanmıştır, endpoint'ler bunları çağırır. Ad alanındaki baş ve sondaki boşluklar silinir, yalnızca boşluktan oluşan ad kabul edilmez (`422`). Hata mesajları `app/routers/musteri.py` başında sabit olarak tutulur.

### Sipariş

| İstek | Ne yapar |
|---|---|
| `POST /siparisler/` | Sipariş oluşturur (`musteri_id`, `urun_id`, `adet`). Müşteri veya ürün yoksa `404`, stok yetersizse `400` döner; `stok_dus` ve sipariş kaydı aynı veritabanı işleminde çalışır |
| `GET /siparisler/` | Siparişleri listeler |
| `GET /siparisler/{siparis_id}` | Tek sipariş getirir, yoksa `404` |
| `PUT /siparisler/{siparis_id}` | Durumu günceller (`beklemede`, `onaylandı`, `iptal`). İptal edilmiş sipariş değiştirilemez, `400` döner |
| `DELETE /siparisler/{siparis_id}` | Siparişi iptal eder (kayıt silinmez), ürün stoğunu geri ekler |

Siparişler SQLite'ta tutuluyor. Sipariş oluşturulurken müşteri varlığı `app/routers/musteri.py` üzerinden kontrol edilir ve stok düşümü `app/routers/urunler.py` içindeki `stok_dus` fonksiyonuyla aynı `baglanti()` bloğunda yapılır.

### Tedarikçi

| İstek | Ne yapar |
|---|---|
| `POST /tedarikciler/` | Tedarikçi ekler (ad, telefon, e-posta, adres). Adres boş olabilir, aynı e-posta için `409`. Telefon 10-11 haneli rakam, e-posta geçerli olmalı, değilse `422` |
| `GET /tedarikciler/` | Tedarikçileri listeler |
| `GET /tedarikciler/{id}` | Tek tedarikçi getirir, yoksa `404` |
| `PUT /tedarikciler/{id}` | Tedarikçiyi günceller (id değişmez). E-posta başka bir tedarikçide kayıtlıysa `409` |
| `DELETE /tedarikciler/{id}` | Tedarikçiyi siler, yoksa `404`. Silinen id tekrar kullanılmaz |

Tedarikçiler SQLite'ta `tedarikciler` tablosunda tutuluyor. Veri erişimi `app/routers/tedarikci.py` içindeki fonksiyonlarda (`kayit_ekle`, `kayitlari_listele`, `id_ile_getir` gibi) toplanmıştır, endpoint'ler bunları çağırır. Tedarikçinin ürünlerle ilişkisi henüz yok, ekip olarak sonra karar verilecek.

### Arayüz

FastAPI ve Jinja2 ile hazırlanan ERP arayüzüne `http://127.0.0.1:8000/arayuz/` adresinden ulaşılabilir.
Ürün, müşteri, sipariş ve tedarikçi KPI kartları ile grafikli kontrol paneli (`/arayuz/`), anlık arama, filtreleme, stok rozetleri ve silme işlemi içeren ürün listesi (`/arayuz/urunler`), aynı isim ve 1 milyar üst sınır kontrollü ürün ekleme (`/arayuz/urunler/ekle`) ile ürün düzenleme (`/arayuz/urunler/{id}/duzenle`), canlı stok önizlemeli stok giriş/çıkış formu ve hareket geçmişi (`/arayuz/urunler/{id}/hareketler`), anlık arama ve silme işlemi içeren müşteri listesi (`/arayuz/musteriler`), müşteri ekleme (`/arayuz/musteriler/ekle`) ve düzenleme (`/arayuz/musteriler/{id}/duzenle`), durum filtreleme, onaylama, bekletme ve stok iadeli iptal işlemleri içeren sipariş listesi (`/arayuz/siparisler`), canlı tutar önizlemeli ve stok kontrollü sipariş oluşturma (`/arayuz/siparisler/ekle`), tedarikçi listesi ve silme işlemi (`/arayuz/tedarikciler`), aynı e-posta kontrollü tedarikçi ekleme (`/arayuz/tedarikciler/ekle`) ve düzenleme (`/arayuz/tedarikciler/{id}/duzenle`) ile yazdırılabilir stok raporu (`/arayuz/rapor`) aktiftir. Siparişi olan ürün ve müşteri silinmeye çalışıldığında uyarı gösterilir.

## Nasıl çalıştırılır

Windows PowerShell için:

```
git clone [https://github.com/aycgee/mini-erp.git](https://github.com/aycgee/mini-erp.git)
cd mini-erp
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

Endpoint'ler `http://127.0.0.1:8000/docs` adresinden denenebilir.

## Sırada ne var

- SonarQube kalite raporu
- Chatbot ile doğal dille sorgulama
- Uygulamanın ekran görüntüleri
- Geliştirme ve gelecek önerileri

Çalışma kurallarımız (branch isimleri, commit mesajları) için [CONTRIBUTING.md](CONTRIBUTING.md) dosyasına bakabilirsiniz.
