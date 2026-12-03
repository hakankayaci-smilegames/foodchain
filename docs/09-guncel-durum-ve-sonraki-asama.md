# Güncel durum ve sonraki geliştirme aşaması

Güncelleme: 30 Kasım 2026. Bu belge güncel uygulama durumunun ve bir sonraki iş paketinin başlangıç noktasıdır. Önceki belgelerdeki tarihli öneriler uygulanmış özellik sayılmaz.

## Sohbetten gelen son yönlendirme

Kullanıcı üç ürünün yeterli olmadığını ve çok sayıda sentetik ürün/veri gerektiğini açıkça belirtti. Marka ve ürün adları yaratıcı, ticari katalog hissi veren kurgusal adlar olacak; ürünler yalnız “sütlü bisküvi” gibi genel adlarla sunulmayacak. Mevcut üç ürün başlangıç örnekleridir. Şimdiki talep durum/sonraki aşama ve sohbet bağlamının devredilmesi, belgelerin güncellenmesi ve main'e commit/push yapılmasıdır; bu belge büyük katalog üretiminin tamamlandığı anlamına gelmez.

## Uygulanan durum

| Bileşen | Mevcut durum | Başvuru |
|---|---|---|
| Ürün kataloğu | Küçük fixture: 2 marka, 3 ürün, 6 parti (`data/demo.json`, varsayılan). Geniş katalog: deterministik üreticiyle 10 marka, 63 ürün, 7 aile, 306 bitmiş parti, 331 analiz sonucu, 9 referans senaryo | `src/foodchain/catalog_gen.py`, [katalog](08-sentetik-urun-katalogu.md) |
| Yerel kiosk | Python/Tkinter, webcam QR, elle giriş; en fazla 3 kısayol düğmesi (`featured` öncelikli), eksik kaynak belgesi uyarısı | `src/foodchain/kiosk.py`, `kiosk_core.py` |
| Veri/API | SQLite records seed (tek işlem, `executemany`), FastAPI okuma uçları, seed başına bir kez kurulan dondurulmuş NetworkX grafı; `FOODCHAIN_DATASET` ile veri seti seçimi, veri setine özgü SQLite dosyası; `/api/lots/{id}/analyses` | `src/foodchain/app.py` |
| Risk | Sentetik risk vakası, kaynak hammaddeden deterministik etki hesabı | `src/foodchain/risk.py` |
| Belgeler | SHA-256 manifest, append-only metin sürümleri ve deterministik parçalar | `src/foodchain/documents.py` |
| Retrieval | Kapalı soru türü → hedef lotun ata altgrafında sınırlı graf yolları → kaynak kapsamlı leksik parça erişimi; yol kesilmesi ve kökeni belgelenmemiş girdi `missing` içinde açıkça bildirilir; hat düğümü varsa aynı hat sorgusu | `src/foodchain/graphrag.py` |
| Ölçüm | Senaryo doğrulaması + süre/bellek raporu | `src/foodchain/benchmark.py` |
| Blockchain | Yerel EVM, değiştirilemez belge/sürüm özeti, yayıncı kontrolü, Python adaptörü, yönetim CLI ve API doğrulaması | [yerel zincir](07-yerel-blockchain.md) |
| Dış AI | AnswerProvider sözleşmesi var; OpenAI/embedding/LLM çağrısı yok | `src/foodchain/ports.py` |

Önceki kod teslimi `29239c2`; öncesi blockchain `f508bad`, belge/retrieval `086d0e0`, risk hesabı `b63715a`. 30 Kasım geniş veri diliminden sonra `uv run pytest -q`: 26 test geçti, 1 canlı zincir testi (bilinçli olarak) atlandı. Canlı zincir testi ve gerçek kiosk penceresi bu turda çalıştırılmadı; kiosk modülünün geniş veriyle içe aktarılması ve kısayol seçimi denetlendi.

## Tamamlanmamış ve dikkat gerektiren yerler

- Laboratuvar ölçümleri, numune zinciri, yöntem, ölçüm sınırı ve sonuç şeması yok. Mevcut besin değerleri sentetik etiket beyanıdır.
- Küçük fixture'da graf yalnız ana girdileri kapsar. Geniş katalogda şeker, yağ, kakao dahil reçetedeki izlenen girdiler grafa bağlıdır; tuz, aroma, kabartıcı gibi yardımcı girdiler bilinçli olarak izlenmez (`partial_demo`).
- Geniş katalogda `production_line` düğümleri vardır ve aynı hat sorgusu çalışır. Aynı hat kaydı çapraz temas kanıtı değildir; temizlik/geçiş kaydı modellenmedi. Küçük fixture'da hat hâlâ yalnız lot metadata'sıdır.
- Kiosk yeni marka adlarını okur; analiz sonuçlarını, canlı zincir doğrulamasını ve retrieval paketini henüz göstermiyor. Ürün API'sindeki genel durum metinleri artık "belge bazlı" ve "yalnız kanıt erişimi" der; belgeye özgü doğrulama ucu gerçek durum kaynağıdır.
- Yerel EVM tek düğümlü geliştirme ağıdır. Ganache arşivlenmiş araçtır; çok kurumlu ağ veya üretim dağıtımı sayılmaz. Daha sonraki ağ tercihi yerel adaptörden ayrı karardır.
- PDF/görsel deposu, OCR, embedding ve kaynaklı LLM cevap doğrulaması yok.
- Katalog değişince belge gövdeleri yeni sürüme çıkar. Önceki sürümün ankrajı yeni sürüme aktarılmaz; toplu ankraj henüz yok.
- Ürün kimliği artık lot adından türetilmiyor; `finished_lot.product_id` kullanılıyor. QR biçimi `FC-AAA-NNN-X..` olarak genişletildi; eski `FC-BIS-00x-A/B` kartları her iki veri setinde çalışır. Testlerin küçük fixture'a bağlı sayımları bilinçli olarak korunmuştur.
- Değişmiş belge ve eski/yeni belge sürümü senaryoları henüz referans setinde değildir; belge deposu bu durumu çalışma anında üretir fakat beklenen sonuç dosyası yoktur.
- Seed başlangıçta `records` tablosunu yeniler; gerçek yazılabilir kayıt yönetimi yoktur. Belge geçmişi ayrı tablolarda korunur.
- Gerçek Raspberry Pi/webcam/dokunmatik performansı sınanmadı. PySide6 konuşulmuştur, fakat uygulama hâlâ Tkinter'dır; geçiş yapılmış gibi sunulamaz.

## Sonraki aşama: geniş sentetik veri üretim hattı

Öncelik katalog ve analiz verisidir. Kiosk tasarımına veya ücretli AI entegrasyonuna geçmeden, sorguları gerçekten sınayabilecek ilişkili veri üretilecek.

**Asistanın önerdiği başlangıç ölçeği:** 8 kurgusal marka, 60 ürün, ürün başına en az 5 bitmiş parti (toplam en az 300). Bu sayılar kullanıcı tarafından verilmiş kesin sayılar değildir; uygulayıcının çalışma hedefidir. Bisküvi/kraker, gofret, bar, cips/ekstrüde atıştırmalık, kuruyemiş karışımı ve kek gibi en az 6 ürün ailesi düşünülür. Her ailenin uygun alanları ve senaryoları ayrıca tanımlanır.

### Uygulama sırası

1. **Kimlik ve şemayı genişlet.** Marka/ürün/reçete sürümü/parti/kuruluş/tesis/hat/olay/belge/numune/analiz ayrı kayıtlardır. BIS-* varsayımlarını kaldırıp açık `product_id` ilişkisi kullan; mevcut demo QR'larına geriye uyumluluğu koru. Yeni ailelerde QR taşıyıcısını değiştirme, kimlik biçimini genişlet.
2. **Tekrar üretilebilir üretici yaz.** Sabit seed ve yapılandırılabilir boyutlarla katalog/graf/belge üret; aynı ayar aynı içerik kimliklerini ve içerikleri üretmeli. Rastgele elle yazılmış büyük JSON yerine küçük okunabilir kurgu tanımları ve üretim komutu kullan. Katalog manifestinde generator/schema sürümü, seed ve sayımlar bulunsun. Çalışma anındaki timestamp deterministik içerik hash'ine karışmasın.
3. **İlişkileri tamamla.** Reçete girdisi → hammadde partisi → dönüşüm → ürün partisi → sevkiyat → teslimat bağlantıları; çoklu tedarikçi, ortak hammadde ve bölünmüş sevkiyat senaryoları üret. Her iddiayı ilgili belgeye bağla. Bilerek eksik kayıtlar hata senaryosu olarak etiketlensin.
4. **Sentetik analiz modelini ekle.** Numune/parti, laboratuvar, rapor, parametre, yöntem, değer, birim, ölçüm sınırı, tarih ve sentetik/provenans alanlarını ayır. Tespit edilmedi, ölçülmedi, rapor yok, uyuşmazlık ve sayısal sonuç farklı durumlar olsun. Eşik/sınır varsa demo senaryo eşiği veya doğrulanmış kaynak sürümü olarak açıkça tanımla; uydurma yasal sınır veya klinik uygunluk üretme.
5. **Referans senaryo seti üret.** Kaynaktan etkilenen partiler, ortak tesis/hat, eksik alerjen beyanı, eksik analiz, çelişen belge, değişmiş belge ve eski/yeni sürüm için beklenen lot/kanıt sonuçları tanımla. Yanlış ilişkili ürünleri negatif örnek olarak ekle. Risk yayılımının referansı LLM'den bağımsız olsun.
6. **Entegrasyonu ölçekle.** Seed/repository işlemlerini birim işlem içinde tut, belge parçalarını güncelle, lot kapsamlı retrieval'ı geniş veri üzerinde ölç. MAX_PATHS=24 / MAX_PATH_DEPTH=8 sınırlarında kesilmeyi görünür yap; sessiz eksiksizlik iddiasından kaçın. Küçük test fixture'ı ve büyük gösterim verisi ayrı seçilebilmeli; mevcut 3 ürün bekleyen testleri büyük katalog sayısına körlemesine değiştirme.
7. **Kioska bağla.** Yüzlerce ürün için tarama/arama akışını koru; katalogdaki her ürüne büyük düğme ekleme. Ürün özeti → parti geçmişi → analiz/kanıt ayrıntısı katmanlarını kullan. Veri eksikliği ve belge bazlı zincir durumu açık gösterilsin; işlemler UI'ı bekletmesin.

### Uygulama durumu — 30 Kasım 2026 (geniş veri dilimi)

| Adım | Durum | Not |
|---|---|---|
| 1. Kimlik/şema | büyük ölçüde uygulandı | `product_id`, `recipe_version`, `production_line`, analiz kaydı (numune/lab/rapor/parametre/yöntem/birim/LOQ/durum) ayrı. Reçete sürümü ayrı kayıt değil, ürün alanıdır. |
| 2. Tekrar üretilebilir üretici | uygulandı | `python -m foodchain.catalog_gen`; sabit seed, aynı parametre → byte düzeyinde aynı dosya. Manifestte generator/schema sürümü, parametreler, başlangıç fixture SHA-256'sı, sayımlar ve içerik SHA-256'sı var; zaman damgası yok. |
| 3. İlişkiler | uygulandı | Kaynak → hammadde partisi → üretim (hat) → bitmiş parti → sevkiyat → market. Çoklu tedarikçi, ortak hammadde, bölünmüş sevkiyat. Girdi miktarları kg, sevkiyat paket biriminde. Bilerek bırakılan boşluklar `intentional_gaps` altında. |
| 4. Analiz modeli | temel düzey | `quantified`, `not_detected`, `not_measured` sonuç durumları; parti düzeyinde `no_report`; iki rapor çelişirse API `conflicting` özetler. Eşik/yasal sınır üretilmez (`threshold_basis=none_defined`). |
| 5. Referans senaryolar | kısmi | Ortak hammadde (6 aile, 75 parti), tek lot, eksik köken, eksik kanıt belgesi, eksik alerjen beyanı (3 ürün), çelişen analiz, rapor yok. Beklenen etki kümeleri üreticinin üretim günlüğünden gelir, `risk.py`'den değil. Değişmiş belge/eski sürüm senaryosu eksik. |
| 6. Entegrasyon/ölçek | uygulandı (masaüstü) | Seed tek işlemde; graf önbelleği; retrieval hedef lotun ata altgrafıyla sınırlı; kesilme görünür. Ölçüm aşağıda. |
| 7. Kiosk | kısmi | Kısayollar en fazla 3; eksik kaynak belgesi partiyi düşürmeden gösterilir; yeni alerjen/hat metinleri. Arama ekranı, analiz katmanı ve zincir durumu henüz yok. |

**Ölçüm (masaüstü x86_64, Python 3.12, Raspberry Pi değil):** 1.186 düğüm / 2.815 kenar / 1.022 belge. Seed + belge sürüm senkronu ≈1,0 s (boş veritabanı), graf kurulumu ≈28 ms, kiosk pasaportu p50 ≈8 ms (en çok 12 ms), retrieval p50 4–7 ms, ortak hammadde etki hesabı ≈150 ms, en yüksek bellek ≈68 MB. 20 örnek partide yol kesilmesi görülmedi. Komut: `FOODCHAIN_DATASET=data/catalog-large.json FOODCHAIN_DB=/tmp/fc.sqlite3 uv run python -m foodchain.benchmark`.

### Raspberry Pi denemesi — 3 Aralık 2026

Donanım: Raspberry Pi 3 Model B (1 GB, armv7l), Raspberry Pi OS 13 trixie, labwc/Wayland, LG HDMI ekran, USB UVC webcam (0c45:6367, MJPG 640×480). Okul ağı HTTPS'i `MEB-CERT-TTVPN` ile araya girerek açtığından Pi GitHub'a TLS ile bağlanamadı; depo SSH/rsync ile kopyalandı, paketler apt (HTTP) ile kuruldu. Ölçümler:

- Zincir dışı testler Pi'de: 24 geçti (≈24 s). Zincir testleri `web3` olmadığı için Pi'de çalıştırılmadı.
- Kamera kare okuma p50 ≈32 ms; pasaport yükleme 22–36 ms.
- OpenCV `QRCodeDetector`: 640×480 sahnede ≈480 ms/kare, QR'sız kare ≈260 ms; laptop ekranından gösterilen QR'ı çözemedi. zbar aynı kareyi ≈99 ms'de çözdü (D21).
- Kiosk tam ekran çalıştı, QR okuma kullanıcı tarafından "iyi hızda" bulundu. labwc altında tam ekranın pencere açıldıktan sonra tekrar istenmesi gerekti.
- Pi düşük voltaj bildirdi (`get_throttled=0x50000`); güç kaynağı değişmeli.

Kalan: dokunmatik ekran denemesi, basılı QR etiketiyle ışık/mesafe denemesi, otomatik başlatma, raf ürünü–sentetik kayıt eşlemesi (D20).

### Arayüz yenileme ve LLM planı — 3 Aralık 2026

Kullanıcı mevcut kiosku okunaksız ve market senaryosuna uygunsuz buldu; 7" dokunmatik ekran kullanılacak, okutma dokunarak başlayabilir, LLM önbelleği kabul edildi (D22, D23). Plan ve durum:

1. Tasarım tabanı 800×480, ölçekleme, kaymayan sayfalı ekranlar — **uygulandı** (`foodchain.ui`).
2. Ürün ekranı ve 5 aşamalı özgeçmiş grafı — **uygulandı**; ham kayıtlar yolculuk sırasıyla (kaynak → market) adım ekranlarında.
3. Adım ayrıntısı, kaynak belge (SHA-256 manifest kontrolü), etiket ve laboratuvar ekranları — **uygulandı**.
4. LLM sağlayıcısı (OpenAI), iddia–kaynak doğrulayıcısı, sahte sağlayıcıyla testler — yapılmadı.
5. Önbellek üretimi (`foodchain.answers build`) ve soru ekranının önbellekten okuması — yapılmadı; şimdilik kalıp cevap.
6. Pi'de performans ölçümü, otomatik başlatma, Tkinter kioskunun kaldırılması — yapılmadı. Arayüz Pi 3B'de HDMI 1280×720'de açıldı; 7" ekranda denenmedi.

Demo verisinde un değirmeni rol bilgisi olmadığı için "aynı tesis" sorusuna ekleniyordu; `facility_role` alanları eklendi.

### Analiz motoru ve profil cevapları — 3 Aralık 2026 (D25)

- `foodchain.analysis`: profil başına karar + kanıt; Kanıt Yeterlilik Endeksi. Raf verisine hat geçiş temizliği kayıtları (`cleanings`: doğrulanmış / yalnız gözle / kayıt yok) eklendi; senaryolar: "glutensiz" mısır cipsi buğdaylı çeşninin üretildiği hatta temizlik kaydı olmadan, çikolata fındıklı gofretten sonra yalnız gözle temizlenmiş hatta.
- Ürün ekranı: alerjen bandı (İçerir / Bulaşma ihtimali / Doğrulanamadı), 8 profil kutusu (her biri kendi sonucunu renkle gösterir), helal ve kanıt halkası; yolculuk grafı ayrı ekranda.
- Pi 3B ölçümü: QR sonrası analiz ≈0,5 s (8 profil ≈0,28 s, alerjen özeti ≈0,13 s, endeks ≈0,04 s, pasaport ≈0,05–0,1 s). Alerjen özeti profil kararlarını tekrar hesaplıyor; gerekirse paylaşılabilir.
- Tarayıcı (crawl) 16 raf ürününde tüm düğme, kutu ve kanıt satırlarına dokundu: 0 hata.
- Yapılmadı: LLM açıklama önbelleği ve iddia–kanıt doğrulayıcı; 7" ekranda dokunmatik deneme; otomatik başlatma.

### Kabul ölçütleri

Durum (30 Kasım): 1–6 numaralı ölçütler `tests/test_large_catalog.py` ile otomatik sınanıyor; "eski belge sürümü retrieval'a karışmıyor" kısmı için ayrı senaryo testi henüz yok; Raspberry Pi ölçümü yapılmadı.

- Üretilen kimlikler benzersiz; bütün zorunlu referanslar çözülüyor; graf yönü ve miktar/tarih/birim tutarlılığı doğrulanıyor.
- En az 60 ürün/300 bitmiş parti çalışma hedefi sayım raporuyla gösteriliyor; her ürünün marka, üretici, açık tanım ve sentetik etiketi var.
- En az iki ürün ailesini etkileyen ortak hammadde vakası ve yalnız bir lotu etkileyen vaka var; beklenen etki kümesi hesapla eşleşiyor.
- Analiz sonuçları lota ve rapor sürümüne bağlanıyor; bilgi yokluğu “uygun/güvenli” olarak yorumlanmıyor.
- Sabit seed ile tekrar üretim deterministik; küçük fixture ile mevcut akış ve geriye uyumlu QR çalışıyor.
- Yanlış lot veya eski belge sürümü retrieval paketine karışmıyor. Kaynak yetersizliğinde açık sonuç dönüyor.
- Büyük veri için süre/bellek ölçümleri kaydediliyor; Raspberry Pi ölçümü yapılmadıysa masaüstü sonucu Pi sonucu gibi sunulmuyor.

## Sonraki entegrasyon sınırları

Veri ve kiosk entegrasyonundan sonra OpenAI adaptörü: API anahtarı depo dışı ortam değişkeni, model seçimi ve maliyet sınırı kullanıcıyla netleştirilecek. Kullanıcı blockchain bilmiyor; dışarıdan servis satın alması veya RPC/ABI hazırlaması beklenmeyecek. Yerel geliştirme ağı ücretsiz ve kendi bilgisayarında kuruluyor. Çok kurumlu ağ istenirse ayrı tasarlanacak. Kişisel sağlık filtreleri dış AI'ye gönderilmeyecek; uygunluk kuralları ve zincir doğrulaması deterministik katmanda kalacak.
