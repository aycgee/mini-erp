# Chatbot nasıl çalışıyor

Chatbot sorulara cevap verir, kayıtları değiştirmez. Kullanıcının sorusu yapay zeka modeline gider.
Model, cevap için bir bilgiye ihtiyaç duyarsa bizim yazdığımız **sorgu fonksiyonlarından** birini ister.
Sorgu çalışır, sonuç modele geri verilir ve model sonucu cümleye çevirir.
Model veritabanına doğrudan erişmez, sadece aşağıdaki sorguları kullanabilir.

```
Soru -> POST /chatbot/sor -> yapay zeka -> sorgu fonksiyonu -> veritabanı
                                  \<---- sonuç ile cümle <----/
```

## Dosyalar

| Dosya | Ne işe yarar |
|---|---|
| `app/sorgular/stok.py` | Stok sorguları |
| `app/sorgular/musteri.py` | Müşteri sorguları |
| `app/sorgular/siparis.py` | Sipariş sorguları |
| `app/sorgular/tedarikci.py` | Tedarikçi sorguları |
| `app/sorgular/temel.py` | Ortak yardımcılar (`arac`, `kucuk_harf`) |
| `app/yapay_zeka.py` | Yapay zeka bağlantısı |
| `app/routers/chatbot.py` | `POST /chatbot/sor` endpoint'i |

Herkes yalnızca kendi modülünün dosyasına yazar. Diğer dosyalara dokunmaya gerek yok.

## Yeni sorgu ekleme

Örnek olarak `app/sorgular/stok.py` dosyasına bakın. Üç adım var:

**1. Sorgu fonksiyonunu yaz.** Sadece okur (`SELECT`), veri eklemez/silmez/güncellemez. Sonuç liste ya da sözlük olarak döner.

```python
def dusuk_stoktaki_urunler(esik: int = 5) -> list[dict]:
    with database.baglanti() as conn:
        satirlar = conn.execute(
            "SELECT id, ad, fiyat, stok_adedi FROM urunler "
            "WHERE stok_adedi <= ? ORDER BY stok_adedi, ad LIMIT ?",
            (esik, EN_COK_SATIR),
        ).fetchall()
    return [dict(s) for s in satirlar]
```

- SQL'e değerleri doğrudan yazmayın, `?` kullanın (yukarıdaki gibi).
- `LIMIT ?, EN_COK_SATIR` ile sonuç sayısını sınırlayın.
- Ad aramasında `kucuk_harf` kullanın, Türkçe harfler (İ, ı) doğru çalışır.

**2. Dosyanın sonundaki `ARACLAR` listesine ekle.**

```python
ARACLAR = [
    arac(
        "dusuk_stoktaki_urunler",                      # sorgunun adı
        "Stoğu belirli bir sayının altında olan ürünleri listeler.",  # ne zaman kullanılacağı
        dusuk_stoktaki_urunler,                        # fonksiyon
        {"esik": {"type": "integer", "description": "Bu sayı ve altı listelenir"}},  # parametreler
        [],                                            # zorunlu parametreler
    ),
]
```

Açıklama önemli: yapay zeka hangi sorguyu çağıracağını bu cümleye bakarak seçer.
Metin parametresi için `"type": "string"`, sayı için `"type": "integer"` yazılır.

**3. Test yaz.** `tests/test_sorgu_<modül>.py` dosyası açın, `tests/test_sorgu_stok.py` dosyasındaki gibi.
Test gerçek yapay zekayı çağırmaz, sadece sorgu fonksiyonunu dener.

## Çalıştırma

1. Proje klasöründe `.env` dosyası olmalı, içinde `GEMINI_API_KEY=anahtar` yazmalı.
   Anahtarı Aycan yönetiyor, sizin anahtara ihtiyacınız yok. Anahtarsız da testler çalışır.
2. `python -m pytest` ile testleri çalıştırın.
3. Anahtarı olan biri sunucuyu açıp `http://127.0.0.1:8000/docs` adresinden `POST /chatbot/sor` ile deneyebilir.

## Kurallar

- Sorgular sadece okur. Veri değiştiren bir şey yazmayın.
- `.env` dosyası ve anahtar GitHub'a girmemeli. `git status` listesinde `.env` görmemelisiniz.
- Aynı adda iki sorgu olmasın. Bunu testler kontrol eder.
