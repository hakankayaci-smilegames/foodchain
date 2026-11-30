# FoodChain

Market kioskunda okutulan ürün kodundan parti bazlı gıda geçmişine, içerik uyarılarına ve kayıt bütünlüğü kanıtlarına ulaşmayı hedefleyen TÜBİTAK 2204 prototipi.

Durum: **yerel Python kiosk prototipi**. Çalışan blockchain ağı, GraphRAG, gerçek üretici entegrasyonu veya klinik doğrulama henüz yoktur. İlk analiz tarihi: **27 Kasım 2026**. Son kapsam güncellemesi: **30 Kasım 2026**.

Ürünler ve üretim geçmişleri kullanıcı talebiyle hayalî/sentetik hazırlanmıştır. Örnek gıda bisküvidir. Kiosk arayüzü yerel Python/Tkinter uygulamasıdır; tarayıcı ekranı kaldırılmıştır. Kod taşıyıcısı QR, içindeki veri parti kimliğidir. Python seçimi uygulamaya geçmiştir.

GraphRAG entegrasyonu kullanıcı gereksinimi olarak eklendi. FoodGraph, gıda bilgi grafı için önerilen bileşen adı; kaynaklı graf/belge erişimi LLM açıklamasını destekleyecek. Henüz uygulanmadı.

## Belgeler

- [Ayrıntılı veri analizi ve veri sözlüğü](docs/01-veri-analizi.md)
- [Yazılım mimarisi ve dil seçimi](docs/02-yazilim-mimarisi.md)
- [Proje mimarisi ve araştırma tasarımı](docs/03-proje-mimarisi.md)
- [Kaynaklar ve doğrulama sınırları](docs/04-kaynaklar.md)
- [Kararlar ve belge güncelleme düzeni](docs/05-kararlar-ve-calisma-duzeni.md)
- [FoodGraph ve GraphRAG entegrasyon analizi](docs/06-foodgraph-ve-graphrag.md)
- [Değişiklik günlüğü](CHANGELOG.md)

Çalışma kuralı: kullanıcının talebiyle yalnızca `main`; yeni dal/worktree oluşturulmaz. Küçük ve anlamlı commitler kullanılır. İlgili mimari/veri belgeleri davranış değişikliğiyle birlikte güncellenir. Sırlar, kişisel sağlık verileri ve gerçek ticari belgeler Git'e alınmaz.

## Yerel kiosk çalıştırma

Python 3.12 ve `uv` ile:

```bash
uv sync --python 3.12
uv run python -m foodchain.kiosk
```

Tkinter Linux kurulumunda yoksa Raspberry Pi OS üzerinde `sudo apt install python3-tk` gerekir. Pencereli geliştirme için `uv run python -m foodchain.kiosk --windowed`; farklı webcam için `--camera 1` kullanın. Varsayılan tam ekrandır. Koyu mavi tarama ekranında kamera ve büyük dokunmatik ürün kontrolleri bulunur. Kamera yoksa üç hayalî bisküviden birini seçin veya `FC-BIS-001-A` gibi parti kodunu elle girin. Ürün ekranı bilgiyi üç sekmeye ayırır: **Ürün özeti**, **Üretim ve taşıma**, **Kaynak kayıtları**. Teknik düğüm kimliklerini kullanıcıya göstermeden anlaşılır aşama başlıklarıyla geçmişi sunar.

Demo QR görsellerini üretmek için:

```bash
uv run python -m foodchain.qr --output demo_qr
```

Bu PNG dosyalarını yazdırın veya başka bir ekranda açıp webcam'e gösterin. QR içeriği yalnızca `FC-BIS-001-A` biçiminde sentetik parti kimliğidir; URL, sağlık verisi veya blockchain kanıtı içermez. **GS1 uyumlu ticari kod değildir.** Raspberry Pi, webcam ve dokunmatik ekranın birlikte çalışması gerçek cihazda ayrıca sınanmalıdır.

`uv run pytest -q` kod çözme, QR üretim/okuma ve graf davranışını doğrular. Veriler açılışta `data/demo.json` dosyasından `data/demo.sqlite3` içine yeniden yüklenir; sürüm salt okunur demodur. Gelecekteki mobil istemci için FastAPI yalnız API olarak korunur; gerekirse `uv run uvicorn foodchain.app:app` ile başlatılabilir. API kökünde web arayüzü yoktur.

Mevcut API ayrıca `/api/risk-cases` ve `/api/risk-cases/DEMO-RISK-UN-01/impact` uçlarında sentetik hammadde inceleme senaryosunu ve erişilen ürün partilerini sunar. Bu, gerçek bir kalite tespiti veya zincir doğrulaması değildir.

GraphRAG ve blockchain arayüzde açıkça henüz entegre edilmedi durumundadır. Sonraki entegrasyon sırası [FoodGraph belgesinde](docs/06-foodgraph-ve-graphrag.md) açıklanır. Uygulama gerçek gıda güvenliği onayı vermez.
