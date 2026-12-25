# mini-erp

![Testler](https://github.com/aycgee/mini-erp/actions/workflows/test.yml/badge.svg)

Küçük işletmelerin stok, sipariş ve müşteri kayıtlarını tek yerden tutabileceği basit bir ERP uygulaması. Python, FastAPI ve SQLite kullanıyoruz. 

## Amaç ve vizyon

Amacımız küçük bir işletmenin günlük kayıt işlerini kolaylaştırmak ve aradığı bilgiye hızlıca ulaşmasını sağlamak.

Projedeki bir diğer amacımız, bir uygulamayı yapay zeka araçlarıyla birlikte baştan sona geliştirmekti. Hangi aracı nerede kullandığımız [Yapay zeka kullanımı](#yapay-zeka-kullanımı) tablosunda ayrıca belirtilmiştir.

## Ekip ve görev dağılımı

| Kişi | Sorumluluk | Durum |
|---|---|---|
| Aycan Genç | Proje altyapısı (iskelet, veritabanı, CI/SonarQube Cloud), stok modülü, chatbot iskeleti ve stok sorguları | Tamamlandı |
| Beyza Özen | Müşteri modülü ve chatbot müşteri sorguları | Tamamlandı |
| Sude Akgün | Sipariş modülü ve chatbot sipariş sorguları | Tamamlandı |
| Selin Damla Akarca | Arayüz ve raporlama | Tamamlandı |
| Neslihan Şahan | Tedarikçi modülü, chatbot tedarikçi sorguları ve sohbet sayfası | Tamamlandı |

## Yapay zeka kullanımı

| Alan | Kullanılan araç |
|---|---|
| Proje iskeleti (FastAPI) | GitHub Copilot |
| Stok modülü | Claude, GitHub Copilot |
| Veritabanı bağlantısı | Claude |
| Stok testleri | Claude |
| Müşteri modülü ve veritabanına geçişi | Claude, GitHub Copilot |
| CI hattı | Claude, GitHub Copilot |
| Kod inceleme ve hata ayıklama | Claude, GitHub Copilot |
| README düzenleme | Claude, GitHub Copilot |
| Chatbot iskeleti ve stok sorguları | Claude |
| Chatbot müşteri sorguları | Claude |
| Chatbot sipariş sorguları | Gemini |
| Chatbot tedarikçi sorguları ve sohbet sayfası | Claude (Claude Code, Opus 5.6) |
| Chatbot'un çalışırken kullandığı model | Google Gemini API |
| Arayüz ve raporlama | Gemini, Claude, GitHub Copilot |
| Sipariş modülü ve testleri | Gemini |
| Tedarikçi modülü ve testleri | Claude, GitHub Copilot |

Yapay zekanın önerdiği kodlar çalıştırılıp testlerle doğrulandı, anlaşılmayan yerler sorularak öğrenildi.

## Testler ve kalite

| Test dosyası | Kapsam | Test sayısı |
|---|---|---|
| `test_urunler.py` | Ürün ve stok işlemleri | 19 |
| `test_musteri.py`, `test_musteri_dogrulama.py` | Müşteri işlemleri ve doğrulama | 23 |
| `test_arayuz.py` | Arayüz ve raporlama sayfaları | 54 |
| `test_siparisler.py` | Sipariş işlemleri, stok düşümü ve silme engeli | 19 |
| `test_tedarikci.py` | Tedarikçi işlemleri ve doğrulama | 15 |
| `test_chatbot.py`, `test_sohbet_sayfasi.py` | Chatbot bağlantısı ve sohbet sayfası | 22 |
| `test_sorgu_*.py` (4 dosya) | Chatbot'un veritabanı sorguları | 29 |
| **Toplam** | | **181** |

Ayrıntılar için [test stratejisi](docs/test-strategy.md).

**SonarQube Cloud** taraması her PR'da ve `main` dalında otomatik çalışır. `main` dalındaki `686d964` analiz sonuçları (26 Aralık 2026):

| Ölçüt | Sonuç |
|---|---|
| Quality Gate | Geçti |
| Test kapsamı | %97,1 |
| Güvenilirlik | A (0 açık bulgu) |
| Bakım yapılabilirlik | A (0 açık bulgu) |
| Güvenlik | 0 açık bulgu; Chart.js bütünlük kontrolü mevcut |
| Yeni koddaki tekrar | %1,66 (Quality Gate sınırı: en fazla %3) |
| Toplam kod tekrarı | %7,5 (ilk ölçüm: %25,7) |

Ayrıca yerel SonarQube Community Build üzerinde daha geniş kural setiyle (**Sonar way comprehensive**) tarama yapıldı ve çıkan sorunlar giderildi. Son taramada açık sorun sayısı 0.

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
    D -->|Başarılı| E[SonarQube Cloud kod analizi]
    E --> F{Quality Gate}
    F -->|Geçti| G[Yeşil tik]
    D -->|Başarısız| H[Kırmızı çarpı]
    F -->|Kaldı| H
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

Ürünler SQLite'ta tutuluyor. Aynı isim kontrolü güncellemede de geçerli. Fiyat, stok ve miktar en fazla 1 milyar olabilir. Sipariş ve iptaller dahil tüm stok değişiklikleri geçmişe kaydedilir. Sipariş modülü stok düşmek için `stok_dus` fonksiyonunu kullanır.

### Müşteri

| İstek | Ne yapar |
|---|---|
| `POST /musteriler/` | Müşteri ekler (ad, telefon, e-posta, adres). Adres boş olabilir, aynı e-posta için `409`. Telefon 10-11 haneli rakam, e-posta geçerli olmalı, değilse `422` |
| `GET /musteriler/` | Müşterileri listeler |
| `GET /musteriler/{id}` | Tek müşteri getirir, yoksa `404` |
| `PUT /musteriler/{id}` | Müşteriyi günceller (id değişmez) |
| `DELETE /musteriler/{id}` | Müşteriyi siler. Siparişi olan müşteri silinemez, `409`. Silinen id tekrar kullanılmaz, çünkü sipariş modülü bu id'yi kullanıyor |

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

Tedarikçiler SQLite'ta `tedarikciler` tablosunda tutuluyor. Veri erişimi `app/routers/tedarikci.py` içindeki fonksiyonlarda (`kayit_ekle`, `kayitlari_listele`, `id_ile_getir` gibi) toplanmıştır, endpoint'ler bunları çağırır. Tedarikçiler henüz ürünlerle ilişkilendirilmiyor.

### Chatbot

`http://127.0.0.1:8000/sohbet` adresindeki sayfadan stok, müşteri, sipariş ve tedarikçiler hakkında Türkçe soru sorulabilir. Chatbot kayıtları yalnızca okur. Çalışması için proje klasöründeki `.env` dosyasında `GEMINI_API_KEY` tanımlı olmalıdır (örnek: `.env.example`). Soru ve sorgu sonuçları Google Gemini API'ye gönderilir. Ayrıntılar: [docs/chatbot.md](docs/chatbot.md).

### Arayüz

FastAPI ve Jinja2 ile hazırlanan arayüze `http://127.0.0.1:8000/arayuz/` adresinden ulaşılabilir.

| Sayfa | Adres | Neler yapılır |
|---|---|---|
| Kontrol paneli | `/arayuz/` | Ürün, müşteri, sipariş ve tedarikçi KPI kartları, grafikler |
| Ürün listesi | `/arayuz/urunler` | Anlık arama, filtreleme, stok rozetleri, silme |
| Ürün ekleme | `/arayuz/urunler/ekle` | Aynı isim ve 1 milyar üst sınır kontrolü |
| Ürün düzenleme | `/arayuz/urunler/{id}/duzenle` | Ürün bilgilerini güncelleme |
| Stok hareketleri | `/arayuz/urunler/{id}/hareketler` | Canlı önizlemeli stok giriş/çıkışı ve hareket geçmişi |
| Müşteri listesi | `/arayuz/musteriler` | Anlık arama, silme |
| Müşteri ekleme ve düzenleme | `/arayuz/musteriler/ekle`, `/arayuz/musteriler/{id}/duzenle` | Müşteri kaydı oluşturma ve güncelleme |
| Sipariş listesi | `/arayuz/siparisler` | Durum filtreleme, onaylama, bekletme, stok iadeli iptal |
| Sipariş oluşturma | `/arayuz/siparisler/ekle` | Canlı tutar önizlemesi, stok kontrolü |
| Tedarikçi listesi | `/arayuz/tedarikciler` | Listeleme, silme |
| Tedarikçi ekleme ve düzenleme | `/arayuz/tedarikciler/ekle`, `/arayuz/tedarikciler/{id}/duzenle` | Aynı e-posta kontrolü |
| Stok raporu | `/arayuz/rapor` | Yazdırılabilir rapor |

Siparişi olan ürün veya müşteri silinmek istendiğinde uyarı gösterilir.

## Ekran görüntüleri

Görüntülerdeki veriler örnektir.

### Kontrol paneli
![Kontrol paneli](docs/ekran/panel.png)

### Ürün listesi
![Ürün listesi](docs/ekran/urunler.png)

### Siparişler
![Sipariş listesi](docs/ekran/siparisler.png)

### Chatbot
![Chatbot sayfası](docs/ekran/chatbot.png)

Soru yazım hatalarıyla yazıldığında da anlaşılabiliyor:

![Yazım hatalı soruya cevap](docs/ekran/chatbot-yazim-hatasi.png)

## Nasıl çalıştırılır

Windows PowerShell için:

```
git clone https://github.com/aycgee/mini-erp.git
cd mini-erp
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python -m uvicorn app.main:app --reload
```

Chatbot için `.env` dosyasındaki `GEMINI_API_KEY` alanına kendi anahtarınızı yazın.

Endpoint'ler `http://127.0.0.1:8000/docs` adresinden denenebilir.

## Geliştirme ve gelecek önerileri

- Kullanıcı girişi ve yetkilendirme eklenmesi
- Toplam kod tekrarını azaltmaya devam etmek (%7,5)
- Tedarikçilerin ürünlerle ilişkilendirilmesi ve satın alma siparişleri
- Bir siparişte birden fazla ürün seçilebilmesi
- Tablolar arasında veritabanı düzeyinde yabancı anahtar kısıtları
- Chatbot'un önceki soruları hatırlayarak sohbeti sürdürebilmesi

## Katkı

Çalışma kurallarımız (branch isimleri, commit mesajları) için [CONTRIBUTING.md](CONTRIBUTING.md) dosyasına bakabilirsiniz.
