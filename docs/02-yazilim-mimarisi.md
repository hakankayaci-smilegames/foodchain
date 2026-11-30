# Yazılım mimarisi ve dil seçimi

Tarih: 30 Kasım 2026 — sürüm 0.3 — **uygulanmamış mimari öneri**.

## Dil kararı

30 Kasım güncellemesi: kullanıcı ürünlerin ve geçmişlerinin hayalî olacağını, çalışan bir gösterimin yeterli olduğunu belirtti. TypeScript'in karmaşık olabileceğini söyleyerek Python/Rust değerlendirmesini istedi. Güncel **asistan önerisi Python**; kullanıcı henüz kesin dil seçimi yapmadı. İlk TypeScript önerisi bu kapsam için geri çekilmiştir.

| Seçenek | Bu prototipe etkisi | Değerlendirme |
|---|---|---|
| Python + FastAPI + HTML/CSS/JavaScript | sunucu, sentetik veri, parti ilişkileri ve deneyler Python'da; tarayıcı için küçük bir ayrı arayüz | önerilen; Rust/React derleme zinciri gerektirmeden gösterim hedeflenir |
| Rust + web arayüzü | güçlü tip/bellek modeli, fakat ownership/borrowing ve ek entegrasyon bilgisi gerekir | mevcut demo hedefinde öğrenme maliyetini haklı çıkaran gereksinim yok [S13] |
| TypeScript + React + Node.js | ileride mobil/web arasında ortak kod avantajı | geçerli alternatif; kullanıcı sadelik kaygısı nedeniyle ilk öneriden geri çekildi |

Python'un bu proje için daha uygun olduğu bir mühendislik değerlendirmesidir; ekibin deneyimi henüz bilinmiyor ve dil performansı ölçülmedi. FastAPI Python ile API geliştirme ve veri doğrulamayı destekler. [S12] Tarayıcı arayüzü Python'a dönüşmez: HTML/CSS ve gerektiği kadar JavaScript kullanılacaktır. Karmaşık bir frontend çatısı ilk gösterim için şart değildir.

## Güncel bileşen önerisi

- **Kiosk:** tarayıcı kiosk modunda HTML/CSS ve küçük JavaScript modülleri. Python sunucusu ekranları ve API'yi sunar. QR/lot girişi; fiziksel okuyucu yoksa elle kod girişi veya örnek kod seçimiyle aynı çözümleme akışı.
- **Sunucu ve alan modeli:** Python + FastAPI; modüler tek uygulama. Sentetik veri üretimi, parti ilişkileri, kayıt doğrulama ve deneyler burada.
- **Veritabanı:** tek makinede demo için SQLite adayı; çok düğümün aynı SQLite dosyasını paylaşması önerilmez. Çok kullanıcılı saha pilotunda PostgreSQL yeniden değerlendirilir.
- **Dosyalar:** yalnız sentetik kanıtlar için yerel klasör; dış nesne deposu ilk demo ön koşulu değildir. Dosyalar açıkça örnek olarak işaretlenir.
- **Uyarı motoru:** genel kural tanımları Python'da doğrulanır; sunucu kişiye özel sağlık filtresi almaz. Tarayıcı yalnız mevcut ürün gerçeklerini oturumdaki filtreyle eşleştirir. Ortak örnek testlerle sunucu/arayüz yorumları tutarlı tutulur.
- **FoodGraph/GraphRAG:** kullanıcı gereksinimi. SQLite kayıtlarından Python/NetworkX graf görünümü, lot/sürüm filtreli belge erişimi ve kaynaklı LLM açıklaması öneriliyor. Ayrı graf veritabanı ve Microsoft GraphRAG paketi zorunlu tutulmuyor. Ayrıntı: [entegrasyon analizi](06-foodgraph-ve-graphrag.md).
- **Zincir adaptörü:** Python'dan gerçek izinli ağa işlem gönderimi, kesinleşme ve özet karşılaştırma. EVM seçilirse web3.py adaydır. [S14]
- **Arka plan işçisi:** outbox ve tekrar deneme; ayrı bir mesaj kuyruğu hizmeti ilk sürüm için şart değildir.
- **Demo yönetimi:** hayalî üretici/taşıyıcı/market rolleri ve veriyi başlangıca döndürme. Kurumsal ERP veya gerçek belge entegrasyonu gerekmez.
- **Mobil:** sonraki aşama; Python API korunabilir. İlk seçenek responsive web/PWA; yerel mobil arayüz ayrı karardır.

Bağımlılık sürümleri uygulama sırasında sabitlenecek. Bu güncellemede paket kurulmadı veya uygulama kodu yazılmadı.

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

Kiosk QR içindeki rastgele URL'yi sunucuya getirttirmez. Alan adı ve kod formatı allowlist ile kontrol edilir; keyfî yönlendirme/SSRF önlenir. Son kullanıcıya açık API tam ticari grafı veya özel dosya adreslerini sızdırmaz.

## Çevrimdışı davranış

Önbellekteki ürün bilgisinde son eşitleme zamanı görünür. Ağ yoksa güncel geri çağırma ve yeni olaylar doğrulanamayabilir; eski kayıt güncel/onaylı gibi sunulmaz. Kiosk çevrimdışıyken yeni üretim olayı yazmaz. Sağlık filtresi kalıcı depoya alınmaz. Kişisel tercihleri içeren ekran/bellek oturum kapanışında sıfırlanır.

## Güvenlik ve işletim

Kimlik doğrulama, kuruluşlar arası yetki sınırı, oran sınırlama, dosya türü/boyut kontrolü, zararlı dosya incelemesi, TLS, gizli anahtar yönetimi, log maskeleme, yedekleme ve geri yükleme doğrulaması planlanır. Hash'lenmiş kayıt silinen belgeyi geri getirmez: veri erişilebilirliği ayrı gereksinimdir.

Başlıca tehditler: üreticinin yanlış beyanı, operatör hesabının ele geçirilmesi, sensörün yanlış yere konması, QR kopyalama, zincir dışı veri değiştirme/silme, anahtar hırsızlığı, eski veriyi tekrar sunma, kuruluşlar arası veri sızıntısı. Blockchain bu tehditlerin tümünü çözmez.

## Uygulama öncesi açık kararlar

Kesin dil seçimi; bisküvi varyantları; kiosk donanımı/işletim sistemi; ekip deneyimi; hedef çağrı; Besu veya Fabric seçiminin kullanıcı değerlendirmesi; sentetik belge ve veri seti kapsamı; uzman kural incelemesi; bağımlılık ve ağ sürümleri. Bu belgede hiçbir öneri kullanıcı tarafından onaylanmış gibi kaydedilmemiştir.

## İlk uygulama durumu — 30 Kasım 2026

Python 3.12, FastAPI, SQLite ve NetworkX ile salt okunur sentetik demo uygulandı. `data/demo.json` başlangıç kaynağıdır; uygulama açılışında SQLite yeniden doldurulur. `/api/products`, `/api/resolve`, `/api/lots/{lot_id}`, `/api/lots/{lot_id}/trace`, `/api/evidence/{evidence_id}` ve `/api/health` çalışır. Kiosk HTML/CSS/JavaScript ile sunulur. Bu ilk sürümde yazma paneli, imza, outbox, gerçek blockchain, belge indeksi veya LLM bulunmaz; yukarıdaki bölümler sonraki mimari hedefleri tarif eder.

## Kiosk donanımı ve giriş kararı — 30 Kasım 2026

Kullanıcıda Raspberry Pi, webcam ve dokunmatik ekran bulunmaktadır. Kodun webcam ile mi, ayrı bir barkod/QR okuyucuyla mı okunacağı henüz seçilmedi. Şimdiki kiosk doğrudan “Ürünü okutun” ekranını açar; örnek ürünler ve elle kod girişi geçici demo girişleridir. Ekrandaki tarama çerçevesi canlı kamera görüntüsü değildir. Tarayıcı adaptörü daha sonra kod metnini mevcut `/api/resolve` akışına verecek; kamera izni, cihaz API ve okuyucu seçimi donanım denemesiyle belirlenecek.
