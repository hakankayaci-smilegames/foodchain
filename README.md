# FoodChain

Market rafındaki ürünün QR'ı okutulunca tarladan rafa özgeçmişini bilgi grafında izleyen, **GraphRAG + kural motoru** ile kullanıcının profiline (Çölyak, alerji, helal, diyabet) göre kanıtlı yorum üreten ve belgelerin değişmediğini blockchain özetleriyle doğrulayabilen **TÜBİTAK 2204-A** prototipi.

Durum (**4 Aralık 2026**): PyQt6 dokunmatik kiosk (Raspberry Pi 3B); 16 ürünlük raf veri seti; **GraphRAG kararları** (128 karar, API'siz bir kez üretildi, kural motoruyla denetlendi); 83 gerçekçi sentetik belge ve belge okuyucu; QR sonrası **risk yollarını gösteren ağ grafı**; A/B/C değerlendirmesinde GraphRAG 15/16 (aynı hat sorularında 4/4). Bütün ürün geçmişi, belge ve sertifikalar sentetiktir; marka adları hayalîdir.

**Yarın buradan devam:** [Güncel durum ve devir notu](docs/09-guncel-durum-ve-sonraki-asama.md) (§0) · [GraphRAG mimarisi](docs/11-graphrag-mimarisi.md) · [Sunum tablosu](docs/12-sunum-urun-senaryolari.md)

Hızlı başlangıç:

```bash
uv sync
FOODCHAIN_DATASET=data/shelf.json uv run python -m foodchain.ui --size 800x480   # kiosk (7" boyutunda pencere)
uv run pytest -q
```

## Belgeler

- [Ayrıntılı veri analizi ve veri sözlüğü](docs/01-veri-analizi.md)
- [Yazılım mimarisi ve dil seçimi](docs/02-yazilim-mimarisi.md)
- [Proje mimarisi ve araştırma tasarımı](docs/03-proje-mimarisi.md)
- [Kaynaklar ve doğrulama sınırları](docs/04-kaynaklar.md)
- [Kararlar ve belge güncelleme düzeni](docs/05-kararlar-ve-calisma-duzeni.md)
- [FoodGraph ve GraphRAG entegrasyon analizi](docs/06-foodgraph-ve-graphrag.md)
- [Yerel blockchain](docs/07-yerel-blockchain.md)
- [Başlangıç ürün kataloğu](docs/08-sentetik-urun-katalogu.md)
- [Güncel durum ve sonraki aşama](docs/09-guncel-durum-ve-sonraki-asama.md)
- [Teknik iyileştirme önerileri](docs/10-teknik-oneriler.md)
- [GraphRAG mimarisi ve değerlendirme](docs/11-graphrag-mimarisi.md)
- [Sunum: ürünler ve gösterecekleri durumlar](docs/12-sunum-urun-senaryolari.md)
- [Değişiklik günlüğü](CHANGELOG.md)

Çalışma kuralı: kullanıcının talebiyle doğrudan `main`; yeni dal/worktree ve PR açılmaz. Küçük ve anlamlı commitler kullanılır. İlgili mimari/veri belgeleri davranış değişikliğiyle birlikte güncellenir. Sırlar, kişisel sağlık verileri ve gerçek ticari belgeler Git'e alınmaz.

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

### Yeni dokunmatik arayüz (PyQt6)

```bash
uv run python -m foodchain.ui                # tam ekran
uv run python -m foodchain.ui --size 800x480 # 7" ekran boyutunda pencere
QT_QPA_PLATFORM=offscreen uv run python -m foodchain.ui --size 800x480 --shots ekranlar/  # tüm ekranları PNG çiz
```

Akış: bekleme ekranı → dokun → kamera ile QR okut (ya da örnek ürün) → ürün ekranı: üstte ad, alerjenler ve tarihler; ortada 5 aşamalı yolculuk grafı (kutuya dokununca o adımın ayrıntısı ve kaynak belgesi); altta sabit soru düğmeleri ile etiket/laboratuvar ekranı. Hiçbir ekran kaymaz; uzun metin "Önceki/Sonraki sayfa" düğmeleriyle sayfalanır. 60 saniye dokunulmazsa bekleme ekranına döner. Soru cevapları şimdilik kayıtlardan kalıpla üretilir ve "Kayıtlardan otomatik özet" diye etiketlenir; LLM cevabı sonraki adımdır (D23). Eski Tkinter kiosk (`foodchain.kiosk`) geçiş süresince duruyor.

### Raf gösterimi: 16 ürün ve A4 QR sayfası

```bash
uv run python -m foodchain.shelf                                   # data/shelf.json üretir (deterministik)
FOODCHAIN_DATASET=data/shelf.json uv run python -m foodchain.qr --sheet demo_qr/raf-qr-a4   # A4 PDF + PNG
FOODCHAIN_DATASET=data/shelf.json uv run python -m foodchain.ui    # kiosk raf verisiyle
```

Raf veri seti 16 hayalî markalı ürün içerir (Mivora, Tanelio, Lorvena, Nobira, Kumbel, Yelmira): bisküvi, kraker, gofret, çikolata, üç cips, süt, ayran, yoğurt, beyaz peynir. Her ürünün etiket bilgileri, "eser miktarda içerebilir" beyanı ve helal sertifikası vardır. Senaryolar: peynirde belgenin süresi dolmuş, çikolatada belge yalnız tesisi kapsıyor, acı biberli cipste belge yok, mısır cipsinde "glutensiz" beyanı var. Ürün ekranındaki helal düğmesi sertifika ayrıntısını açar.

### Raspberry Pi'ye sıfırdan kurulum (pi/ betikleri)

```bash
cd ~/Desktop                      # Türkçe sistemde de klasör adı Desktop
git clone https://github.com/hakankayaci-smilegames/foodchain.git
bash foodchain/pi/install.sh      # paketler + masaüstü kısayolu + açılışta otomatik başlatma
```

Depo özel olduğu için `git clone` GitHub kullanıcı adı ve şifre yerine **kişisel erişim belirteci (token)** ister. Okul ağı GitHub'a TLS bağlantısını engelleyebilir; klonlarken telefon hotspot'u kullanın. Güncellemek için: `cd ~/Desktop/foodchain && git pull`, sonra masaüstündeki kısayola tıklayın.

- Başlat / yeniden başlat: masaüstündeki **FoodChain Kiosk** ya da `~/Desktop/foodchain/pi/kiosk.sh`
- Kapat (yeniden açılmaz): `~/Desktop/foodchain/pi/stop.sh` — uzaktan: `ssh li@<pi-ip> '~/Desktop/foodchain/pi/stop.sh'`
- Otomatik başlatmasız kurulum: `bash pi/install.sh --no-autostart`; kaldırma: `bash pi/install.sh --remove`
- Kayıt dosyası: `~/.cache/foodchain-kiosk.log`. Açılışta kiosk çökerse 3 sn sonra kendiliğinden yeniden açılır.
- **Arduino Nano (LED, buzzer, sesli anlatım butonu):** Nano'yu Pi'ye USB ile takın; kiosk ilk `/dev/ttyUSB*`/`ttyACM*` aygıtını kendiliğinden bulur (`FOODCHAIN_NANO=/dev/ttyUSB1` ile seçilir, `FOODCHAIN_NANO=` ile kapatılır). Okuma ekranında LED yanar, QR okununca yanıp söner + bi-bip, rapor ekranında söner. Butona basınca kısa özet (ürün adı ve olası tehlikeler) `espeak-ng` ile Türkçe okunur; ürün okutulmadıysa kamera açılır ve nasıl okutulacağı söylenir. Kurulum betiği `espeak-ng` kurar ve kullanıcıyı `dialout` grubuna ekler (oturumu kapatıp açın). Ses için Pi'nin 3,5 mm çıkışına hoparlör takın. Devre ve Nano kodu: [arduino/README.md](arduino/README.md).

### Raspberry Pi (3 Aralık 2026'da Pi 3B üzerinde denendi)

32 bit Raspberry Pi OS için PyPI'da OpenCV tekerleği olmadığından bağımlılıklar `apt` ile kurulur ve depo sistem Python'uyla çalıştırılır (zincir/`web3` Pi'de kullanılmaz):

```bash
sudo apt install python3-opencv python3-networkx python3-fastapi python3-pydantic python3-qrcode python3-tk python3-pil.imagetk python3-pyzbar python3-pyqt6 fonts-inter python3-pytest python3-httpx
cd foodchain && PYTHONPATH=src python3 -m pytest -q --ignore=tests/test_blockchain.py
PYTHONPATH=src python3 -m foodchain.kiosk
```

Yeni arayüz için `PYTHONPATH=src python3 -m foodchain.ui`. SSH üzerinden masaüstüne açmak için başa `DISPLAY=:0` ekleyin (Pi'de Qt'nin Wayland eklentisi kurulu değil; XWayland/xcb kullanılır). `pyzbar` kuruluysa QR çözücü olarak zbar kullanılır, yoksa OpenCV'ye düşülür. QR çözme arayüzü dondurmamak için ayrı iş parçacığında çalışır. Pi 3 için resmî 5,1 V / 2,5 A adaptör kullanın; düşük voltaj kamerayı ve çözmeyi yavaşlatır.

Geniş sentetik katalog (63 ürün, 306 parti) için:

```bash
uv run python -m foodchain.catalog_gen
FOODCHAIN_DATASET=data/catalog-large.json uv run python -m foodchain.kiosk --windowed
FOODCHAIN_DATASET=data/catalog-large.json uv run python -m foodchain.qr --output demo_qr_large
```

İlk komut sabit seed ile her seferinde aynı dosyayı üretir ve kaydetmeden önce bütünlüğünü doğrular. Senaryo ve süre ölçümü: `FOODCHAIN_DATASET=data/catalog-large.json FOODCHAIN_DB=/tmp/fc.sqlite3 uv run python -m foodchain.benchmark`.

`uv run pytest -q` kod çözme, QR üretim/okuma, graf, retrieval ve geniş katalog senaryolarını doğrular. Veriler açılışta `data/demo.json` dosyasından `data/demo.sqlite3` içine yeniden yüklenir; sürüm salt okunur demodur. Gelecekteki mobil istemci için FastAPI yalnız API olarak korunur; gerekirse `uv run uvicorn foodchain.app:app` ile başlatılabilir. API kökünde web arayüzü yoktur.

Mevcut API ayrıca `/api/risk-cases` ve `/api/risk-cases/DEMO-RISK-UN-01/impact` uçlarında sentetik hammadde inceleme senaryosunu; `/api/documents` ve `/api/documents/{id}/verify` uçlarında belge manifesti/bütünlük durumunu; `POST /api/retrieve` uç noktasında da graf+belge kanıt paketini sunar. Risk ve ürün verileri sentetiktir. Belge doğrulaması yapılandırılmış yerel zincirden okunur.

GraphRAG retrieval temeli API'de bulunur; LLM ile üretilmiş cevap henüz yoktur; yerel blockchain ankrajı ayrı yönetim komutuyla yapılır. Uygulama gerçek gıda güvenliği onayı vermez. Entegrasyon sınırları ve gerekli dış erişimler [FoodGraph belgesinde](docs/06-foodgraph-ve-graphrag.md) açıklanır.

Yerel EVM geliştirme zinciri ve belge ankrajı uygulanmıştır. Kurulum, kayıt ve değiştirilmiş dosya karşılaştırması için [yerel blockchain rehberi](docs/07-yerel-blockchain.md) kullanılabilir. Bu ağ tek bilgisayarlık prototiptir; kiosk ekranının canlı doğrulama durumuna bağlanması henüz yapılmadı.

Sentetik ürünler artık Mivora Luniva, Mivora Kavrino ve Tanelio Pofira adlarıyla modellenmiştir. Marka/kuruluş, ambalaj, besin beyanı ve parti kapsamı [ürün kataloğunda](docs/08-sentetik-urun-katalogu.md) açıklanır.
