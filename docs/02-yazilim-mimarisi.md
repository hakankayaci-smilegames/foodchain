# Yazılım mimarisi ve dil seçimi

Tarih: 27 Kasım 2026 — sürüm 0.1 — **uygulanmamış mimari öneri**.

## Dil kararı

Ana uygulama dili olarak **TypeScript** seçilmesini öneriyorum. Kiosk arayüzü, API, veri sözleşmeleri ve açıklanabilir uyarı motoru aynı dilde geliştirilebilir. React için TypeScript desteği ve React Native'in TypeScript kullanımı resmî dokümantasyonda yer alır. [S7, S8] Bu tercih ekranların mobilde değişmeden çalışacağı anlamına gelmez; ortak kullanılabilecek kısım öncelikle veri tipleri, doğrulama ve alan kurallarıdır.

| Seçenek | Bu projedeki avantaj | Maliyet / karar |
|---|---|---|
| TypeScript + React + Node.js | kiosk web uygulaması, API ve mobil için ortak alan modeli | önerilen ana yığın; çalışma zamanında ayrıca veri doğrulama gerekir |
| Dart + Flutter | kiosk ve mobilde ortak arayüz yaklaşımı | API ve zincir entegrasyonunda ilave ekosistem; mevcut web odaklı ihtiyaçta ilk seçim değil |
| Python API + TypeScript UI | veri analizi/bilimsel deneylerde uygun | iki uygulama dili ve iki sözleşme yüzeyi; Python deney araçlarında sonradan kullanılabilir |

Bu tablo projenin ihtiyaçlarına yönelik mühendislik değerlendirmesidir; performans kıyası yapılmış değildir. Bağımlılık sürümleri, işletim sistemi ve kiosk donanımı belirlendikten sonra desteklenen sürümlere sabitlenecektir. Şu anda paket kurulumu yapılmaz.

## Önerilen bileşenler

- **Kiosk:** React + TypeScript, tarayıcı kiosk modunda web/PWA yaklaşımı. USB okuyucunun klavye gibi çalışması ilk donanım adayıdır; gerçek cihazla doğrulanır.
- **API:** Node.js + TypeScript; modüler tek uygulama. NestJS yapılandırılmış modüller için adaydır. İlk sürüm mikroservislere bölünmez.
- **Veritabanı:** PostgreSQL; parti ve olay ilişkileri, sürümlü reçeteler, yetkiler ve okunabilir sorgu projeksiyonları. İlk aşamada ayrı grafik veritabanı gerekmez.
- **Dosyalar:** erişim kontrollü, S3 uyumlu nesne deposu; içerik özetleri ve sürümlü kanıt referansları.
- **Uyarı motoru:** sürümlü deterministik kurallar; girdiye bağlı gerekçe; sağlık filtresi cihazda çalışır. Sunucu genel ürün gerçeklerini sağlar.
- **Zincir adaptörü:** olay özeti gönderme, kesinleşme kontrolü, zincirden kanıt okuma; uygulama alan modelinden ayrılır.
- **Arka plan işçisi:** outbox kayıtlarını zincire gönderir, tekrar dener ve projeksiyonu günceller. Aynı kaynak kodunda ayrı süreç olabilir.
- **Üretici/denetçi paneli:** yetkili veri girişi, dosya ekleme, kabul/itiraz ve düzeltme. Kiosk herkese açık yazma aracı olmaz.
- **Mobil:** ilk kiosk prototipinden sonra; PWA'nın mobil kullanımı veya React Native/Expo. Seçim cihaz gereksinimleriyle yapılır.

## Veri akışı

1. Yetkili kuruluş bir olay ve kanıt referanslarını gönderir.
2. API kimlik, rol, şema, miktar ve bağlantı kurallarını doğrular.
3. Olay ve outbox tek PostgreSQL işlemiyle kaydedilir. Kayıt `pending_anchor` durumundadır.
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

**Önerilen başlangıç:** Besu üzerinde dört doğrulayıcıyla izinli QBFT ağı; uygulama TypeScript, yalnız kayıt sözleşmesi için küçük bir Solidity katmanı. Solidity ihtiyacı dil seçimini geçersiz kılmaz; ana uygulama TypeScript kalır. Fabric seçilirse sözleşme/SDK dil ve sürüm uyumluluğu uygulamadan önce ayrıca doğrulanır.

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

## API yetenekleri: henüz kesin sözleşme değil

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

Pilot ürün ve veri ortağı; kiosk donanımı/işletim sistemi; ekip deneyimi; hedef çağrı; Besu veya Fabric seçiminin kullanıcı değerlendirmesi; kaynak belgelerin erişimi; uzman kural incelemesi; bağımlılık ve ağ sürümleri. Bu belgede hiçbir öneri kullanıcı tarafından onaylanmış gibi kaydedilmemiştir.
