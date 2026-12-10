# mini-erp

Küçük işletmelerin stok, sipariş ve müşteri kayıtlarını tutabileceği basit bir ERP uygulaması. Python ve FastAPI ile yazıyoruz. Proje üniversitedeki dönem projemiz olarak grupça geliştiriliyor, henüz bitmedi.

İleride doğal dille soru sorup stok bilgisi alabilmeyi de eklemeyi düşünüyoruz (örneğin "kaç kalem kaldı?" gibi).

## Ürün işlemleri

- `POST /urunler/` ile yeni ürün eklenir (ad, fiyat, stok adedi)
- `GET /urunler/` ile eklenen ürünler listelenir
- `GET /urunler/{id}` ile tek ürün getirilir. Olmayan id için `404` döner.
- `PUT /urunler/{id}` ile ürün bilgileri güncellenir (id değişmez)
- `DELETE /urunler/{id}` ile ürün silinir

Ürünler şimdilik bellekte duruyor, yani uygulamayı kapatınca silinir. Veritabanını sonraki adımda ekleyeceğiz.

## Müşteri işlemleri

- `POST /musteriler/` ile yeni müşteri eklenir (ad, telefon, e-posta, adres). Adres boş bırakılabilir. Aynı e-posta ikinci kez eklenirse `409` döner.
- `GET /musteriler/` ile tüm müşteriler listelenir
- `GET /musteriler/{id}` ile tek müşteri getirilir. Olmayan id için `404` döner.
- `PUT /musteriler/{id}` ile müşteri bilgileri güncellenir (id değişmez)
- `DELETE /musteriler/{id}` ile müşteri silinir. Silinen id bir daha kullanılmaz, çünkü sipariş modülü müşteri id'sini kullanacak.

Müşteriler de şimdilik bellekte duruyor. Veritabanına geçilirken sadece `app/routers/musteri.py` içindeki veri erişim fonksiyonları (`kayit_ekle`, `kayitlari_listele`, `id_ile_getir` gibi) değişecek.

## Nasıl çalıştırırım

Önce projeyi bilgisayarına indir:

```
git clone https://github.com/aycgee/mini-erp.git
cd mini-erp
```

Sonra sanal ortam oluşturup aç (Windows PowerShell için):

```
python -m venv .venv
.venv\Scripts\Activate.ps1
```

Gerekli paketleri kur ve uygulamayı başlat:

```
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Tarayıcıda `http://127.0.0.1:8000/docs` adresini açarsan endpoint'leri orada deneyebilirsin.

## Testler

Sanal ortam açıkken proje klasöründe şunu yaz:

```
python -m pytest
```

## Otomatik testler

Her pull request'te ve main'e kod girdiğinde GitHub Actions testleri kendiliğinden çalıştırır. Testler geçmezse PR'da kırmızı çarpı görünür. Ayar dosyası `.github/workflows/test.yml`.

## Yapay zeka kullanımı

Projede kod yazarken ve kontrol ederken yapay zeka araçlarından yararlanıldı:

- **Claude:** kod önerileri, hata ayıklama, test yazımı ve PR'lardaki değişikliklerin gözden geçirilmesi
- **GitHub Copilot:** FastAPI iskeleti, kod düzenleme ve düzeltmeler

Yapay zekanın önerdiği kodlar çalıştırılıp testlerle doğrulandı, anlaşılmayan yerler sorularak öğrenildi.

## Sırada ne var

Veritabanı bağlantısı, müşteri, tedarikçi, sipariş ve raporlama modülleri, en son da doğal dille sorgulama.

Çalışırken uyduğumuz kurallar (branch isimleri, commit mesajları) için [CONTRIBUTING.md](CONTRIBUTING.md) dosyasına bakabilirsin.

## Arayüz

Uygulamanın basit HTML arayüzüne şu adresten ulaşabilirsiniz:

http://127.0.0.1:8000/arayuz/

Arayüz FastAPI ve Jinja2 kullanılarak hazırlanmıştır. Ana sayfada uygulama modüllerine ait menüler bulunur. Henüz tamamlanmayan modüller için “Hazırlanıyor” mesajı gösterilir.

Görmek için repoyu klonla > gerekli paketleri kur ve uygulamayı başlat >
python -m uvicorn app.main:app --reload > tarayıcınızda http://127.0.0.1:8000/arayuz/ adresi açın.