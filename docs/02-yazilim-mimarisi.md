# Yazılım mimarisi ve dil seçimi

Tarih: 30 Kasım 2026 — sürüm 0.4. **3 Aralık güncellemesi:** kiosk artık PyQt6 (`foodchain.ui`, D22), QR çözücü zbar (D21), analiz motoru (`foodchain.analysis`, D25) ve GraphRAG paketi (`foodchain.rag`, D26) eklendi. Güncel mimari şeması ve modül tablosu [devir notunda](09-guncel-durum-ve-sonraki-asama.md); aşağıdaki Tkinter anlatımı tarihsel kayıttır.

## Dil kararı

Kullanıcı ürünlerin ve geçmişlerinin hayalî olacağını ve çalışan bir kiosk istedi. Python uygulamaya alındı. Kullanıcının son düzeltmesiyle tarayıcı arayüzü kaldırılıp yerel Tkinter arayüzüne geçildi.

| Seçenek | Bu prototipe etkisi | Değerlendirme |
|---|---|---|
| Python + Tkinter + FastAPI | Tkinter yerel kiosk; FastAPI yalnız gelecek mobil istemci ve entegrasyonlar için API | uygulanan tercih; ana uygulama Python |
| Rust + web arayüzü | güçlü tip/bellek modeli, fakat ownership/borrowing ve ek entegrasyon bilgisi gerekir | mevcut demo hedefinde öğrenme maliyetini haklı çıkaran gereksinim yok [S13] |
| TypeScript + React + Node.js | ileride mobil/web arasında ortak kod avantajı | geçerli alternatif; kullanıcı sadelik kaygısı nedeniyle ilk öneriden geri çekildi |

Python'un bu proje için uygunluğu bir mühendislik değerlendirmesidir; ekibin deneyimi ve Raspberry Pi üzerindeki performans henüz ölçülmedi. Tkinter Python'un standart GUI arayüzüdür. [S20] Mevcut FastAPI veri uçları korunmuştur; kiosk bu işlevleri yerel süreçte çağırır.

## Güncel bileşen önerisi

- **Kiosk:** yerel Tkinter tam ekran pencere. Başlangıçta kamera ve QR okutma alanı; ürün seçimi ve elle parti kodu girişi demo yedeğidir. OpenCV webcam karesindeki QR'ı çözer, Pillow görüntüyü Tkinter'a taşır. Sonuç ekranında parti bilgisi, içerik uyarıları, üretim/taşıma geçmişi ve kaynaklar gösterilir.
- **Sunucu ve alan modeli:** Python + FastAPI; modüler tek uygulama. Sentetik veri üretimi, parti ilişkileri, kayıt doğrulama ve deneyler burada.
- **Veritabanı:** tek makinede demo için SQLite adayı; çok düğümün aynı SQLite dosyasını paylaşması önerilmez. Çok kullanıcılı saha pilotunda PostgreSQL yeniden değerlendirilir.
- **Dosyalar:** yalnız sentetik kanıtlar için yerel klasör; dış nesne deposu ilk demo ön koşulu değildir. Dosyalar açıkça örnek olarak işaretlenir.
- **Uyarı motoru:** mevcut demoda ürünün etiketli uyarıları gösterilir; kişiye özel sağlık filtresi henüz yoktur. Gelecekte genel kurallar Python'da doğrulanır ve kiosk oturumu özel bilgileri kalıcı kaydetmez.
- **FoodGraph/GraphRAG:** kanonik kayıt deposu SQLite; NetworkX türetilmiş sorgu grafı. İleri izleme risk etki hesabı için deterministik kalır. Belge araması ve grafik yolları aynı kanıt paketine toplanır. Özgün belge zincir dışında sürümlü saklanır; yalnız manifest/hash ve zincir makbuzu ankrajlanır. OCR/görsel çıkarımı onaylanmadan kanonik kayıt veya sağlık kuralı üretmez. Ayrı graf veritabanı veya Microsoft GraphRAG paketi seçilmiş değildir. Ayrıntı: [teknik başlangıç ve taslak sözleşmeler](06-foodgraph-ve-graphrag.md).
- **Zincir adaptörü:** Python'dan gerçek izinli ağa işlem gönderimi, kesinleşme ve özet karşılaştırma. EVM seçilirse web3.py adaydır. [S14]
- **Arka plan işçisi:** outbox ve tekrar deneme; ayrı bir mesaj kuyruğu hizmeti ilk sürüm için şart değildir.
- **Demo yönetimi:** hayalî üretici/taşıyıcı/market rolleri ve veriyi başlangıca döndürme. Kurumsal ERP veya gerçek belge entegrasyonu gerekmez.
- **Mobil:** sonraki aşama; korunmuş Python API kullanılabilir. Mobil istemci türü ayrı karardır.

Uygulanan bağımlılıklar `pyproject.toml` ve `uv.lock` içinde tutulur.

## Veri akışı

1. Yetkili kuruluş bir olay ve kanıt referanslarını gönderir.
2. API kimlik, rol, şema, miktar ve bağlantı kurallarını doğrular.
3. Olay ve outbox tek veritabanı işlemiyle kaydedilir. Kayıt `pending_anchor` durumundadır.
4. İşçi, tanımlanmış kanonik içerikten hash üretir ve izinli ağa yazar.
5. Zincir kesinleşmesi doğrulanınca işlem/blok referansı kayda bağlanır: `anchored`.
6. Kiosk kodu çözer, yayımlanabilir ürün/lot görünümünü alır; kanıtın durumunu ve tazeliğini gösterir.
7. Sağlık filtresi seçilmişse, yalnız oturum belleğinde genel ürün verisiyle eşleştirilir.

DB ile blockchain atomik tek işlem değildir. “Sunucuya kaydedildi”, “zincire gönderildi” ve “kesinleşti” ayrı durumlardır. Zincir hatasında kayıt onaylanmış gibi gösterilmez. Tekrar denemede aynı olay iki kere eklenmez. Düzeltme, orijinali değiştirerek değil yeni olayla yapılır.

## Blockchain seçenekleri ve tercih

| Yaklaşım | Güçlü yanı | Sınırı | Konumu |
|---|---|---|---|
| Tek DB + hash bağlantılı günlük | hızlı, ucuz karşılaştırma tabanı | tek yönetici geçmişi yeniden yazabilir; dağıtık blockchain sayılmaz | deneylerde karşılaştırma |
| Hyperledger Fabric | kurum kimliği, yetki ve özel veri paylaşımı yaklaşımı | sertifika, üyelik ve ağ işletimi daha karmaşık | kurumsal pilot alternatifi [S9] |
| Besu izinli QBFT ağı | EVM ekosistemi, açık doğrulayıcı kümesi, küçük özet sözleşmesi | özetler ve metaveri ağ üyelerine görünür; anahtar/yetki işletimi gerekir | ilk gerçek blockchain prototipi için öneri [S10] |

**Önerilen başlangıç:** Besu üzerinde dört doğrulayıcıyla izinli QBFT ağı; uygulama Python, yalnız kayıt sözleşmesi için küçük bir Solidity katmanı. Hazır ağ yazılımını Rust veya Python ile baştan yazmak gerekmez. Fabric seçilirse sözleşme/SDK dil ve sürüm uyumluluğu uygulamadan önce ayrıca doğrulanır.

QBFT onaylı doğrulayıcılarla çalışır; resmî belge doğrulayıcıların üçte birinden fazlasının kaybında blok üretiminin durabileceğini belirtir. [S10] Dört düğümlü düzenekte tek düğüm arızası deneyi planlanır; sonuç ölçülmeden dayanıklılık iddiası yazılmaz.

Aynı bilgisayardaki dört konteyner bağımsız dört kurum değildir. Böyle bir sergi demosunda ortak hata alanı ve tek yönetici kontrolü açıkça belirtilir. Gerçek dağıtıklık için farklı kuruluşlarda bağımsız anahtarlar, makineler ve yönetişim gerekir. İş kanıtı madenciliği veya halka açık token bu prototipin ihtiyacı değildir.

## Zincir sözleşmesinin önerilen sorumlulukları

- Yetkili kurum/anahtarları rol bazında kabul etme, iptal etme ve rotasyon geçmişi.
- `eventId` için bir kez içerik özeti kaydetme; aynı kimlikle farklı içerik yazımını reddetme.
- Şema sürümü ve düzeltme bağlantısını kaydetme.
- Yetkisiz yazmayı ve yeniden oynatmayı önleme; zincir/uygulama alanı ayrımı.
- Değişiklik olaylarını dışa verme; sorgu ve dış doğrulamayı destekleme.

Sözleşme gıdanın sağlıklı, reçetenin gerçek veya sertifikanın doğru olduğunu onaylamaz. Özel anahtarlar kioskta veya kaynak depoda bulunmaz. Ağ üyeliği ile iş kaydı yazma yetkisi ayrı kontrol edilir. Sözleşme yöneticisinin hangi yetkileri olduğu ve hangi değişiklikleri yapabildiği açıkça belgelenir.

## Temel varlıklar

`Organization`, `Site`, `ActorRole`, `KeyVersion`, `Product`, `ProductVersion`, `RecipeVersion`, `Ingredient`, `IngredientRelation`, `Lot`, `PackageUnit`, `TraceEvent`, `EventInput`, `EventOutput`, `CustodyTransfer`, `OwnershipTransfer`, `Shipment`, `Sensor`, `Measurement`, `Evidence`, `Sample`, `LabResult`, `Certificate`, `Recall`, `RuleVersion`, `OutboxEntry`, `AnchorReceipt`.

İlişkiler: ürünün çok sürümü; sürümün çok lotu; dönüşümün çok giriş/çıkış lotu; lotun çok sevkiyatı ve kanıtı olabilir. Besin ve içerik kayıtları ürün sürümüne, istisna/analiz kayıtları gerekirse lota bağlanır. Erişim sınıfı belge ve olay seviyesinde uygulanır.

## GraphRAG sınırları

LLM kayıtların otorite kaynağı veya sağlık uyarısı karar vericisi olmaz. FoodGraph ilişkileri, kaynak belge parçaları, deterministik sorgu/uyarı sonuçları ve bağımsız blockchain doğrulaması bir kanıt paketinde birleştirilir. Cevap kaynaklarıyla gösterilir; yetersiz veride yanıt sınırlandırılır. Geri çağırma gibi tam sonuç gerektiren sorgular vektör top-k aramasına bırakılmaz.

İlk demo genel ürün sorularıyla çalışır; kişisel sağlık filtresi LLM sunucusuna gönderilmez. Sağlık içerebilen serbest sohbet ileride ayrıca tasarlanır. Graf/indeks türetilmiş görünümdür; kaynak sürümü değişince yenilenir. API/LLM yokken yapılandırılmış ürün ekranı çalışmaya devam edebilir; bu çıktı LLM cevabı diye adlandırılmaz.

## API yetenekleri: henüz kesin sözleşme değil

- Genel ürün sorusu: ürün/lot + soru türü → açıklama, kaynak parçaları, graf yolu, eksikler ve doğrulama durumları.
- Kod çözme: ham kod → ürün, lot/seri, ayrıştırma uyarısı.
- Ürün ve lot görünümü: sürümlü içerik, besin, geçmiş ve eksikler.
- Geriye/ileriye izleme: kaynaklar ve etkilenen çıktılar.
- Olay ekleme, karşı taraf kabul/itirazı, yeni düzeltme olayı.
- Kanıt ekleme ve yayımlanabilir kanıt doğrulaması.
- Geri çağırma/bloke durumu; kayıt tazeliği.
- Kural paketi: imzalı/sürümlü genel paket; kişisel filtre sunucuya gönderilmez.

Kiosk yalnız `FC-AAA-NNN-X` biçimindeki (ör. `FC-BIS-001-A`, `FC-GOF-104-03`) yerel demo parti kimliklerini kabul eder; QR içindeki URL'yi açmaz. Gerçek ürün kimliği ve GS1 eşlemesi sonraki aşamada tasarlanacaktır. Son kullanıcıya açık API tam ticari grafı veya özel dosya adreslerini sızdırmamalıdır.

## Çevrimdışı davranış

Önbellekteki ürün bilgisinde son eşitleme zamanı görünür. Ağ yoksa güncel geri çağırma ve yeni olaylar doğrulanamayabilir; eski kayıt güncel/onaylı gibi sunulmaz. Kiosk çevrimdışıyken yeni üretim olayı yazmaz. Sağlık filtresi kalıcı depoya alınmaz. Kişisel tercihleri içeren ekran/bellek oturum kapanışında sıfırlanır.

## Güvenlik ve işletim

Kimlik doğrulama, kuruluşlar arası yetki sınırı, oran sınırlama, dosya türü/boyut kontrolü, zararlı dosya incelemesi, TLS, gizli anahtar yönetimi, log maskeleme, yedekleme ve geri yükleme doğrulaması planlanır. Hash'lenmiş kayıt silinen belgeyi geri getirmez: veri erişilebilirliği ayrı gereksinimdir.

Başlıca tehditler: üreticinin yanlış beyanı, operatör hesabının ele geçirilmesi, sensörün yanlış yere konması, QR kopyalama, zincir dışı veri değiştirme/silme, anahtar hırsızlığı, eski veriyi tekrar sunma, kuruluşlar arası veri sızıntısı. Blockchain bu tehditlerin tümünü çözmez.

## Uygulama öncesi açık kararlar

Raspberry Pi işletim sistemi ve gerçek kamera denemesi; ekip deneyimi; hedef çağrı; Besu veya Fabric seçimi; uzman kural incelemesi; gerçek ürün için GS1/GTIN stratejisi ve ağ sürümleri açıktır.

## İlk uygulama durumu — 30 Kasım 2026

Python 3.12, FastAPI, SQLite ve NetworkX ile sentetik demo uygulanmıştır. `data/demo.json` başlangıç kaynağıdır; yapılandırılmış kayıtlar açılışta seed edilir. Kanıt metinleri `document_versions` ve `document_chunks` tablolarına append-only biçimde yansıtılır; manifest SHA-256 içerir. `/api/documents*` belge manifesti/doğrulama, `POST /api/retrieve` sınırlı graf+leksik retrieval paketi sunar. Kiosk yerel Tkinter penceresidir. Gerçek PDF/görsel blob deposu, OCR, vektör embedding, LLM, outbox ve blockchain ağı henüz yoktur.

İlk mimari geliştirme dilimi olarak `RiskCaseRecord` Pydantic sözleşmesi ve salt okunur etki hesabı eklendi. Sentetik `DEMO-RISK-UN-01`, `UN-01` girdisinden erişilebilen bitmiş ürün partilerini, market hedeflerini ve kaynak kanıtları döndürür. Etki sonucu tam graf traversalıyla hesaplanır; snapshot özeti deterministik hash'tir, blockchain makbuzu değildir. Risk kayıtları da açılıştaki sentetik seed ile yeniden yazıldığı için bu henüz yazılabilir olay yönetimi değildir.

## Kiosk donanımı ve giriş kararı — 30 Kasım 2026

Kullanıcıda Raspberry Pi, webcam ve dokunmatik ekran vardır. **Prototip tarama kararı:** standart QR taşıyıcısı + uygulamaya ait sentetik parti kimliği (`FC-BIS-001-A`). Özel bir görsel kod sistemi geliştirilmez. Tkinter uygulaması OpenCV ile webcam görüntüsünü alır, QR'ı çözer, yalnız bilinen parti kimliklerini kabul eder ve FoodGraph/SQLite verisini açar. Aynı kodlar `python -m foodchain.qr` ile PNG olarak üretilebilir. Bu demo kodları GS1 standardına uygun ticari ürün kimliği sayılmaz. GS1 Digital Link gerçek ürün için GTIN ve lot alanlarını taşıyabilen bir sonraki tasarım adayıdır. [S21] QR kopyalanabilir; yalnız başına özgünlük ya da blockchain doğrulaması sağlamaz. Webcamin Raspberry Pi üzerinde okuma hızı ve ışık koşulları henüz ölçülmedi.

### Kioskta yüksek hacimli verinin sunumu

Kütüphane örneğinden alınan görsel ilkeler koyu lacivert çalışma yüzeyi, merkezî ana görev ve büyük mavi dokunmatik kontrollerdir. Kiosk içeriği okunabilirlik için aşamalıdır: **Ürün özeti** ilk görünümde içerik, uyarılar ve besin bilgisini gösterir; **Üretim ve taşıma** kronolojik tedarik adımlarını kullanıcı dilinde açıklar; **Kaynak kayıtları** dayanak metinleri ayrı listeler. Ham düğüm kimlikleri ve kaynak ID'leri ana akışta gösterilmez. Böylece ayrıntı kaybolmadan ilk ekranın yükü azaltılır. Bu sunum katmanı aynı `load_passport` sonucu ve FoodGraph verisini kullanır; veri şeması değişmez.

### Yerel zincir dilimi

30 Kasım 2026 devamında `blockchain.py` LocalEVMProvider ve `chain_cli.py` yönetim komutları eklendi. Belge SHA-256 özetleri gerçek bir yerel EVM sözleşmesine yazılır; `/api/documents/{id}/verify` zincirden okur. Yukarıdaki “blockchain ağı yok” ifadeleri önceki dilimin durumudur; çok kurumlu üretim ağı hâlâ yoktur. Kurulum, güven sınırı ve geri kazanım [yerel blockchain rehberinde](07-yerel-blockchain.md) açıklanır.

### Katalog veri modeli

Marka ve kuruluş kayıtları SQLite `records` görünümüne seed edilir; ürünler bu kimliklere başvurur. Besin beyanı ürün seviyesinde, üretim/hat/miktar bilgileri parti seviyesindedir. Katalog kapsamı ve sentetik veri sınırları [ürün kataloğu belgesinde](08-sentetik-urun-katalogu.md) tutulur. Laboratuvar ölçümleri ayrı bir sonraki modelleme işidir.

### Sonraki veri ölçekleme paketi

Güncel uygulama/eksikler ve katalog üretici mimarisinin iş sırası [güncel durum belgesinde](09-guncel-durum-ve-sonraki-asama.md) toplanmıştır. Ürün kimliğini lot metninden türetme, BIS-* QR kısıtları, küçük fixture seçimi ve tüm kataloğu kiosk düğmeleriyle gösterme yaklaşımı geniş veri entegrasyonundan önce ele alınmalıdır.

### Geniş veri dilimi — 30 Kasım 2026

`catalog_gen.py` deterministik katalog üreticisi ve `validate()` bütünlük denetimidir (benzersiz kimlik, referans çözümü, DAG, girdi tarihi ≤ ürün tarihi, sevk ≤ parti miktarı, tüketim ≤ hammadde miktarı, analiz değer/durum tutarlılığı, içerik SHA-256). `app.py` veri setini `FOODCHAIN_DATASET` ile seçer, seed'i tek işlemde yazar ve grafı seed başına bir kez kurup dondurur (`nx.freeze`); çağıranlar grafı değiştirmemelidir. Yeni uç: `GET /api/lots/{id}/analyses` (sonuçlar + parametre özeti; rapor yoksa `no_report`). `benchmark.py` seçili veri setinde senaryo doğrulaması ve süre/bellek raporu üretir. Kiosk kısayolları en fazla üç üründür; tarama ana yol olarak kalır.

## Güncel modüller — 4 Aralık 2026

| Modül | Görev |
|---|---|
| `foodchain.rag.batch` | Sağlayıcıdan bağımsız toplu üretim: `export` (iş dosyası) → alt ajan parçaları (`shard`) ya da `run --provider` → `import` (doğrulayıcı + kural motoru denetimi) |
| `foodchain.rag.providers` | offline / OpenAI / Anthropic / Gemini; ortak `complete(system, user)`; `DECISION_PROMPT` |
| `foodchain.docgen.skeleton` | Belge iskeleti: kayıt gerçekleri + deterministik ayrıntılar, kuruluş başına antet; içerik denetimi |
| `foodchain.docgen.pdf` | PDF çizimi (reportlab, DejaVu) ve 150 dpi sayfa PNG'leri; Pi'de çalışmaz, çıktılar depoda |
| `foodchain.clock` | Gösterim tarihi (`dataset.reference_date`, `FOODCHAIN_TODAY`) |
| `foodchain.ui.star` | Yıldız ağ grafı: düğüm seçimi, `star_links` (akış / risk yolu), çizim |
| `foodchain.ui.screens.PageReader` | Belge okuyucu (kaydırma, yakınlaştırma) — D28 |
| `pi/` | Pi kurulum, başlatma (çökünce yeniden), durdurma betikleri |

Kiosk ağsızdır: kararlar `data/answers/`, belge metinleri `data/shelf-documents.json`, sayfalar `data/docs/` içinden okunur.
