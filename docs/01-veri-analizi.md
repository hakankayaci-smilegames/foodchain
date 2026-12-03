# Gıda geçmişi: ayrıntılı veri analizi

Tarih: 30 Kasım 2026 — sürüm 0.2 — analiz önerisi.

**Güncel kapsam:** kullanıcı ürünlerin ve geçmişlerinin hayalî/sentetik olacağını, çalışan bir gösterimin yeterli olduğunu netleştirdi. Bu katalog olası veri alanlarının referansıdır; demo için bütün alanlar veya gerçek üretici entegrasyonu gerekmez. Bisküvi olumlu karşılanan ana örnektir; Python seçilmiş ve uygulanmıştır. Üç ürün başlangıç setidir; geniş sentetik katalog sonraki önceliktir.

Bu katalog, tutulabilecek verilerin kapsamını tanımlar. Her alanın bütün ürünler için bulunabileceği veya toplanmasının zorunlu olduğu anlamına gelmez. Mevzuat yükümlülüğü listesi değildir. Kaynaklar [ayrı belgede](04-kaynaklar.md); aşağıdaki alan tasarımı projeye yönelik önerimizdir.

## 1. Tasarımın temeli

Bir ürün çeşidi, üretim partisi ve tekil paket ayrı varlıklardır. Aynı markanın aynı ürünü farklı tarihlerde başka reçeteyle ve başka tarlalardan üretilebilir. Sağlık uyarısı ve geri çağırma bu ayrımı korumalıdır.

Geçmiş tek bir düz çizgi değildir: girdiler birleşir, çıktılar bölünür, ürün yeniden işlenebilir. Temel model yönlü bir parti/olay grafıdır. Fiziksel dönüşüm, paketleme hiyerarşisi, ticari mülkiyet ve fiziksel muhafaza ayrı ilişkilerdir. Döngü oluşturan geriye bağlantı reddedilir; yeniden işlemede yeni parti kimliği açılır.

Asıl soru her kayıt için şudur: **Kim, hangi ürün/parti üzerinde, neyi, ne zaman, nerede yaptı; ne kadar mal girdi/çıktı; hangi kanıtla söyledi?**

GS1 EPCIS olay yaklaşımı veri alışverişinde referans alınır; ilk prototip tam EPCIS uyumluluğu iddia etmez. Dönüşüm, sevkiyat ve paketleme olayları için dışa aktarım eşlemesi daha sonra doğrulanacaktır. [S1]

## 2. Öncelik ve erişim etiketleri

- **P0:** ilk prototipte gerekli. Veri yoksa eksikliği görünür olmalı.
- **P1:** saha pilotunda değerli; ürünün gerektirdiği alanlar seçilir.
- **P2:** ileri araştırma/entegrasyon; ilk sürümü engellemez.
- **K:** tüketiciye açık yayımlanabilir özet.
- **İ:** yalnız ilgili işletmeler ve yetkili denetçi.
- **H:** hassas veri; gerekliliği ayrıca gerekçelendirilir, zincire yazılmaz.

Her tablodaki alanlar tek sütunda sıralansa da uygulamada ayrı alan/ilişki olarak modellenir. Bir kayıt hem açık özet hem kısıtlı ayrıntı taşıyabilir.

## 3. Her kaydın ortak veri zarfı

| Alan grubu | Ayrıntı | Öncelik / erişim |
|---|---|---|
| Kimlik | kayıt UUID'si, kayıt türü, şema sürümü, kurum içi/dış sistem referansı | P0 / K-İ |
| Veri sahibi | beyan eden kuruluş, kayıt yapan rol, sorumlu kuruluş, imzalayan anahtar kimliği | P0 / K-İ |
| Zaman | olay zamanı, sunucuya ulaşma zamanı, kayıt zamanı, geçerlilik başlangıç/bitişi, saat dilimi/ofset | P0 / K-İ |
| Kaynak | manuel/ERP/sensör/laboratuvar/ithal dosya/simülasyon; kaynak sistem ve belge bağlantıları | P0 / K-İ |
| Nitelik | beyan/ölçüm/tahmin/bağımsız inceleme; kontrol kapsamı ve kontrol tarihi | P0 / K-İ |
| Eksiklik | bilinmiyor, ölçülmedi, paylaşılmadı, uygulanamaz, bekleniyor; gerekçe | P0 / K |
| Yaşam döngüsü | taslak, gönderildi, kabul edildi, reddedildi, düzeltildi, iptal edildi | P0 / K-İ |
| Bütünlük | içerik özeti, imza, belge özetleri, zincir işlem/blok referansı, doğrulama zamanı | P0 / K-İ |
| Düzeltme | önceki kayıt referansı, düzeltme nedeni, yerine geçen kayıt, inceleyen rol | P0 / K-İ |
| Gizlilik | erişim sınıfı, saklama politikası, yayımlanabilir görünüm sürümü | P0 / İ |

`null`, `0`, `false` ve boş metin eş anlamlı değildir. Örneğin gluten değeri boşsa sıfır kabul edilmez. Görünür bir alanın kökeni gerekirse kaynak kayda kadar açılabilmelidir. Gerçek ve sentetik kayıtlar aynı ortamda karışmamalı; sentetik ekranlar açıkça işaretlenmelidir.

## 4. Kimlik, kod ve ürün tanımı

| Varlık | Tutulabilecek alanlar | Öncelik / erişim |
|---|---|---|
| Ürün çeşidi | ürün ID, GTIN varsa değeri, marka, ticari ad, yasal ürün adı, kategori, alt kategori, dil | P0 / K |
| Ürün sürümü | reçete sürümü, etiket sürümü, başlangıç/bitiş tarihi, önceki sürüm | P0 / K-İ |
| Parti | üretici parti kodu, kurum kimliğiyle birleşik benzersiz anahtar, miktar/birim, üretim tesisi | P0 / K-İ |
| Paket | seri numarası varsa değer, net miktar, dara, ambalaj tipi, bağlı parti | P0 lot; P1 seri / K |
| Tarihler | üretim, ambalajlama, STT/TETT türü ve tarihi, açıldıktan sonraki talimat | P0 / K |
| Kod taşıyıcı | QR, GS1 DataMatrix, EAN/UPC, NFC; ham okuma, ayrıştırma sonucu, güvenli çözücü adresi | P0 QR/barkod; P2 NFC / K-İ |
| Lojistik birim | koli/palet kimliği, SSCC varsa değer, üst-alt ambalaj ilişkisi ve geçerlilik zamanı | P1 / İ |
| Kullanım | saklama, hazırlama, pişirme, porsiyon ve tüketim talimatı, dil/etiket görseli | P0 / K |
| Menşe | bileşen menşei ile nihai üretim/ambalajlama ülkesi ayrı | P0 / K |

GS1 Digital Link ürün kimliği ile lot/seri gibi niteleyicileri web adresinde temsil etmek için referanstır. Örnek şablon: `https://<guvenilir-alan>/01/<GTIN14>/10/<LOT>`; yer tutucular gerçek GS1 kaydı değildir. Gerçek kullanımda anahtar, kontrol basamağı, karakter ve kaçış kuralları doğrulanır. Standart EAN barkodundan tek başına üretim lotu çıkarılamaz. [S2]

Okuma yalnız ürün çeşidine ulaşıyorsa kiosk bunu söylemeli; kesin lot geçmişi gösterilmemeli. Kullanıcı lotu ambalajdan girebilir. OCR ancak yardımcı olur, kullanıcı doğrulaması gerekir. Son okutulan aynı ürünün lotu otomatik devralınmaz. QR kopyalanabildiği için geçerli kod, paketin orijinalliğinin kesin kanıtı değildir.

## 5. Kurumlar, kişiler ve aracılar

| Grup | Alanlar | Öncelik / erişim |
|---|---|---|
| Kuruluş | sistem kimliği, ticari ad, faaliyet türü, kamuya açık kayıt/onay bilgisi, doğrulama kaynağı | P0 / K-İ |
| Tesis | tesis kimliği, GLN varsa değer, tesis türü, şehir/ülke, faaliyet kapsamı | P0 / K |
| Yetki | rol, kuruluş üyeliği, aktiflik, imza anahtarı, yetkinin geçerlilik tarihleri | P0 / İ |
| Aracı | komisyoncu, kooperatif, tüccar, ithalatçı, ihracatçı, distribütör, depo işletmecisi | P0 model; P1 ayrıntı / K-İ |
| Ticari işlem | satıcı, alıcı, mal sahibi, sözleşme/sipariş/irsaliye referansı, mülkiyet devri zamanı | P0 taraflar; P1 belge / İ |
| Muhafaza | fiziksel teslim eden/alan, konum, teslim koşulu ve kabul/itiraz | P0 / K-İ |
| Kişi/iletişim | yetkili işletme iletişimi; çalışan adı, imzası, sürücü bilgisi yalnız gerekliyse | P1 / H |
| Ticari maliyet | satın alma/satış fiyatı, vergi, komisyon, navlun, ödeme referansı, para birimi | P2 / İ |

Bir aracı malı hiç fiziksel olarak görmeden satışa aracılık edebilir. Taşıma zincirine hayalî bir durak eklenmez. Vergi numarası, gerçek kişi işletmesi, açık adres ve plaka kişisel veri içerebilir; tüketici görünümüne otomatik aktarılmaz.

## 6. Tarla ve bitkisel üretim

| Aşama | Alanlar | Öncelik / erişim |
|---|---|---|
| Arazi | tarla kimliği, üretici, bölge, yaklaşık konum; kesin koordinat/parsel sınırı ve alan | P0 bölge; P1 ayrıntı / K-İ |
| Ürün | tür, çeşit, tohum/fide tedarikçisi ve lotu, ekim/dikim tarihi, üretim yöntemi | P0 tür/hasat; P1 kalan / K-İ |
| Toprak | numune tarihi, laboratuvar, pH, organik madde, tuzluluk, besin/ağır metal analizleri | P2 / İ |
| Su | kaynak türü, sulama tarihleri/miktarı, su analizleri, numune konumu | P1 / K-İ |
| Gübre | ürün ve lot, bileşim, doz/birim, uygulama tarihi/yöntemi, uygulanan alan | P1 / İ |
| Bitki koruma | ticari ürün/etken madde, lot, doz, tarih, uygulama alanı, gerekçe, kayıt belgesi | P1 / İ |
| Hasat öncesi | kullanılan ürünün geçerli talimatına bağlı bekleme süresi, kontrol kaynağı/sürümü | P1 / İ |
| Çevre | hava sıcaklığı, yağış, nem, don/sel olayı, veri kaynağı ve ölçüm sıklığı | P2 / K-İ |
| Hasat | zaman aralığı, yöntem, ekipman, hammadde partisi, miktar, kalite sınıfı, ilk depolama | P0 / K-İ |
| Analiz | pestisit kalıntısı, mikotoksin, ağır metal, mikrobiyoloji; kapsam ve sonuç belgeleri | P1 / K-İ |
| Sertifika | organik/iyi tarım vb. iddia, kuruluş, kapsam, numara, süre, doğrulama durumu | P1 / K-İ |

İlaçlama kaydının olmaması, hiç ilaç kullanılmadığını göstermez. Organik iddiası sertifika kapsamına ve geçerliliğine bağlanır. Analiz yokken “kalıntısız” yazılmaz.

## 7. Hayvansal üretim ve diğer kaynaklar

| Kaynak | Alanlar | Öncelik / erişim |
|---|---|---|
| Süt | çiftlik/sürü kimliği, sağım/toplama zamanı, tank partisi, soğutma başlangıcı, sıcaklık, miktar | P1 / K-İ |
| Hayvan sağlığı | veteriner işlem referansı, ilaç uygulaması, ürünle ilişkili arınma süresi, yetkili kontrol | P1 / İ-H |
| Yem | tedarikçi, yem lotları, bileşim ve analiz, kullanım aralığı | P2 / İ |
| Et | hayvan/grup kimliği, yetiştirici, sevk/kesim tesisi ve tarihi, karkas-parça parti bağı | P1 / K-İ |
| Yumurta | işletme/kümes/sürü, üretim-toplama tarihi, sınıflandırma, paketleme lotu | P1 / K-İ |
| Balık | tür, av/yetiştirme, bölge, av/hasat tarihi, tekne/çiftlik, indirme ve buzlama | P1 / K-İ |
| Bal | arılık/bölge, hasat dönemi, ekstraksiyon partisi, karışım kaynakları, analiz | P2 / K-İ |
| İthal girdi | menşe, ihracatçı/ithalatçı, gümrük ve sağlık belgesi referansı, sınır kabul olayı | P1 / K-İ |

Sürü ve çalışan sağlığı verileri tüketiciye açılmaz. İlk prototipte bu modüllerin hepsini doldurmak yerine seçilen ürünün gerektirdikleri kullanılır.

## 8. Fabrika, reçete ve dönüşüm

| Grup | Alanlar | Öncelik / erişim |
|---|---|---|
| Kabul | gelen lot, tedarikçi, tartım, kabul zamanı, numune, ambalaj/mühür durumu, kabul/red nedeni | P0 / K-İ |
| Reçete | sürümlü bileşen ağacı; alt bileşenler, katkılar, işlem yardımcıları ve taşıyıcı maddeler | P0 / K-İ |
| Bileşen miktarı | kullanılan girdi lotu, miktar/birim, oran; açık etiket bilgisi ve gizli formül ayrı | P0 / İ; etiket K |
| Dönüşüm | giriş lotları, çıkış lotları, işlem türü, başlangıç/bitiş, tesis/hat, parti numarası | P0 / K-İ |
| Süreç | yıkama, ayıklama, öğütme, karıştırma, fermantasyon, pastörizasyon, pişirme, soğutma | P0 özet; P1 parametre / K-İ |
| Parametre | hedef/ölçülen sıcaklık, süre, basınç, pH, su aktivitesi, cihaz ve yöntem | P1 / İ |
| Kritik kontrol | tehlike, ürün/süreç özel sınır, ölçüm, sapma, düzeltici işlem, inceleyen | P1 / İ |
| Hat hijyeni | önceki ürün, alerjen değişimi, temizlik yöntemi, tarih, doğrulama/numune | P1 / İ |
| Kütle dengesi | giriş/çıkış, eklenen su, buharlaşma, atık, yan ürün, fire, tolerans ve gerekçe | P0 basit; P1 ayrıntı / İ |
| Yeniden işleme | önceki lot ve miktar, izin/gerekçe, yeni reçete ve yeni çıkış lotu | P1 / İ |
| Serbest bırakma | kalite kabulü, bloke/karantina, inceleyen rol, tarih ve karar belgesi | P0 / K-İ |

Kütle dengesi ürün özelinde değerlendirilir: 100 kg unun işlenmesiyle su eklenmiş hamur 100 kg'dan ağır olabilir. Birim dönüşümü olmadan kg, litre ve adet toplanmaz. Yoğunlukla dönüşüm yapılırsa yoğunluk, sıcaklık ve kaynak kaydedilir.

Alt bileşen ağacı sağlık uyarısı için önemlidir: “çikolata” girdisinin içindeki süt/soya gibi bileşenler kaybolmamalıdır. Alt bileşen kaydı yoksa tamamlanmış gibi değerlendirilmez.

## 9. Ambalaj ve etiket

- Birincil/ikincil ambalaj malzemesi, tedarikçi, lot, gıda temas uygunluk belgesi (P1 / İ).
- Dolum/kapama tarihi, hat, net miktar kontrolü, sızdırmazlık/vakum/modifiye atmosfer ölçümleri (P1 / İ).
- Paket-lot-koli-palet ilişkisi, yeniden paketleme ve etiket değişimi (P0 lot; P1 hiyerarşi / K-İ).
- Etiket metni/görseli ve sürümü; bileşen, alerjen, besin değeri, saklama ve tarih alanları (P0 / K).
- Baskı ve kod doğrulama; yanlış etiket, çift kod, okunamayan kod olayı (P1 / İ).
- Geri dönüştürülebilirlik, malzeme ayırma talimatı; belgesiz çevre iddiası yayımlanmaz (P2 / K).

## 10. Taşıma, depolama ve market

| Grup | Alanlar | Öncelik / erişim |
|---|---|---|
| Sevkiyat | sevkiyat ID, lotlar/miktarlar, gönderen/alan, çıkış-varış yeri ve zamanları | P0 / K-İ |
| Taşıyıcı | firma, taşıma türü, araç/konteyner kimliği, alt taşıyıcı, mühür, soğutma sistemi | P0 firma; P1 kalan / K-İ |
| Sürücü | yalnız zorunlu operasyon referansı ve yetkili erişim | P2 / H |
| Teslim | gönderici beyanı, alıcı kabul/itirazı, miktar farkı, hasar, gecikme, belge/imza | P0 / K-İ |
| Güzergâh | planlanan/gerçek duraklar, aktarma, toplam mesafe, konum örnekleri | P1 / İ; özet K |
| Depo | depo/bölme kimliği, giriş-çıkış, yer değiştirme, stok ve raf durumu | P0 olay; P1 ayrıntı / K-İ |
| Sensör | cihaz, seri, model, kalibrasyon/geçerlilik, pil, örnekleme sıklığı, lotla ilişki aralığı | P1 / İ |
| Ölçüm | zaman, sıcaklık, bağıl nem, şok/eğim/ışık gerekirse; birim, hassasiyet, kalite bayrağı | P1 / K-İ |
| Sapma | sınırın kaynağı, aşılan süre, en düşük/yüksek, sensör kesintisi, inceleme sonucu | P1 / K-İ |
| Market | kabul, arka depo, rafa çıkış, son kontrol, iade, satıştan çekme | P0 kabul/bloke; P1 kalan / K-İ |
| Raf ömrü | STT/TETT ayrımı, saklama koşulu, ambalaj/açılma durumu, kontrol zamanı | P0 / K |

Sıcaklık kaydı ürünün iç sıcaklığını göstermeyebilir; ölçüm konumu belirtilir. Sensörün araçta bulunması her lotu ölçtüğü anlamına gelmez. Eksik ölçüm aralığı “sınır aşılmadı” sayılmaz. Ürün için geçerli sınır belirlenmeden genel bir sıcaklık eşiği uygulanmaz. Tek sapmadan “zehirli” sonucu çıkarılmaz; inceleme durumu sunulur.

## 11. Laboratuvar, kanıt ve belgelendirme

P0: kanıt ID, belge türü, belgeyi düzenleyen kuruluş, kapsamındaki lot/ürün, tarih, geçerlilik, dosya özeti, erişim sınıfı, beyan/inceleme durumu.

P1: numune kimliği, numune alan, numunenin alındığı lot/yer/zaman, mühür ve numune teslim zinciri, laboratuvar/akreditasyon kapsamı, rapor numarası, analiz metodu/sürümü, analit, sonuç, birim, tespit ve tayin sınırları, ölçüm belirsizliği, kullanılan limit ve kaynağı, rapor revizyonu.

Örnek analit grupları: gluten, süt proteini, patojen/mikrobiyolojik göstergeler, pestisit kalıntıları, mikotoksin, ağır metal, antibiyotik kalıntısı, besin öğeleri. Ürün türüne göre seçilir.

“Tespit edilmedi”, sıfır demek değildir. `<LOQ` sonuçları karşılaştırma niteleyicisiyle saklanır. Bir numune raporu bütün ürün çeşitlerine veya sonraki lotlara genellenmez. İmzalı belge bile içeriği bağımsız olarak doğrulanmadıysa üretici beyanı seviyesinde kalabilir. Belge üzerindeki imza doğrulaması, analiz kapsamının uygunluğundan ayrı sonuçtur.

## 12. İçerik ve besin verileri

| Veri | Ayrıntı | Öncelik |
|---|---|---|
| Bileşen | standart kimlik, etiket adı/eş anlamlıları, sıralama, alt bileşen, köken, oran biliniyorsa | P0 |
| Alerjen | içerir, içerebilir/çapraz temas, üretici tarafından yokluğu beyan edilmiş, bilinmiyor | P0 |
| Kanıt | etiket/üretici/analiz/sertifika kaynağı; belge ve ürün/lot/reçete kapsamı | P0 |
| Besin | enerji kJ/kcal, yağ, doymuş yağ, karbonhidrat, şekerler, protein, tuz; lif varsa | P0 |
| Temel | 100 g / 100 ml / porsiyon; porsiyon miktarı ve birimi; hazırlanmış/satıldığı hali | P0 |
| Ayrıntı | ilave şeker, poliol, nişasta, sodyum, laktoz, potasyum, fosfor, fenilalanin varsa | P1-P2 |
| Ölçüm niteliği | etiket/analiz/reçete hesabı, yöntem, yuvarlama, tolerans, tarih | P0 kaynak; P1 yöntem |
| Özel iddia | glutensiz/laktozsuz/şeker ilavesiz vb.; iddianın metni, kapsamı ve dayanağı | P0 metin; P1 kanıt |

Besin alanları K; hassas reçete oranları İ. ABD etiketindeki toplam karbonhidrat ile Türkiye etiketindeki alanların kapsamı aynı varsayılmaz. Kaynak ülke/etiket standardı ve tanım tutulur; lif/poliol için körlemesine çıkarma yapılmaz.

Türkiye'deki 14 alerjen grubunu kapsayan kod listesi tasarlanır: gluten içeren tahıllar, kabuklular, yumurta, balık, yer fıstığı, soya, süt, sert kabuklu meyveler, kereviz, hardal, susam, kükürt dioksit/sülfitler, acı bakla, yumuşakçalar. İstisna ve sınırlar güncel mevzuat metnine bağlanmalıdır; yalnız isim eşleştirme yeterli değildir. [S3]

## 13. Sağlık uyarısı: veri ve karar modeli

Kiosk teşhis veya tedavi sistemi olmayacaktır. “Diyabet hastaları yiyemez” gibi evrensel yasaklar üretmez. İlk kapsam alerjen/çölyak için gerekçeli içerik uyarısı, diyabet için porsiyonla birlikte besin bilgisidir. Çölyakta gluten ve çapraz temas bilgisi önemlidir; diyabette karbonhidrat miktarı ve porsiyon önem taşır. [S4, S5]

| Konu | Gereken veri | Önerilen çıktı | Kapsam |
|---|---|---|---|
| Çölyak | sürümlü reçete, gluten kaynakları, çapraz temas beyanı, kapsamlı kanıt | gluten bileşeni / çapraz temas uyarısı / yetersiz bilgi | P0 |
| Gıda alerjisi | seçilen alerjen ve alt bileşenler, içerir/içerebilir ayrımı | hangi bileşenden kaynaklandığıyla uyarı | P0 |
| Diyabet | karbonhidrat, şekerler, porsiyon, etiket temeli | miktar gösterimi ve kişisel beslenme planına göre değerlendirme | P0 bilgi |
| Laktoz intoleransı | laktoz miktarı/iddiası ve dayanak | laktoz bilgisi, belirsizlik; süt alerjisinden ayrı | P1 |
| Hipertansiyon | porsiyonda tuz/sodyum, kaynak tanımı | sayısal bilgilendirme; genel kişisel yasak yok | P1 |
| Fenilketonüri | aspartam/fenilalanin beyanı, özel etiket | uzman incelemesi sonrası kaynaklı özel uyarı | P2 |
| Böbrek hastalıkları | potasyum/fosfor/protein/sodyum ve kişisel plan | ilk prototipte kişiye özel karar yok | P2 |
| Gebelik/bağışıklık | ürün işleme ve saklama, uzman kaynakları | ilk prototipte kişiye özel karar yok | P2 |
| İlaç etkileşimi | ilaç, doz, klinik bağlam ve güvenilir etkileşim veri tabanı | ilk prototip kapsamı dışında | P2 |

Son gruplar olası veri ihtiyaçlarını gösterir; bu belge onların tıbbi kurallarını tanımlamaz. Vegan/vejetaryen/helal gibi tercihler sağlık uyarısı olarak sunulmaz; ayrı filtrelerdir.

### Her uyarının alanları

`warningId`, konu kodu, uyarı türü, önem düzeyi, kullanıcı metni, gerekçe, tetikleyen bileşen/ölçüm, kaynak kayıtları, kapsanan ürün/lot/reçete, değerlendirme zamanı, kural ID/sürümü, bilgi eksikleri, gözden geçiren uzman rolü ve geçerlilik tarihi.

Karar durumları: **saptanan içerik riski**, **olası çapraz temas**, **değerlendirme için veri yetersiz**, **incelenen kapsamda eşleşen risk bulunamadı**. Son durum “güvenle yiyebilirsiniz” anlamına gelmez. Uyarı önceliği ve veri eksikliği ayrı tutulur; biri diğerini gizlemez. Renk yanında metin ve simge bulunur.

Üretici belgesi, etiket, reçete ve analiz çelişirse otomatik güvenli sonucu verilmez; çelişki kaydı ve inceleme açılır. “Glutensiz” etiketi buğday alerjisi için tek başına uygunluk sonucu vermez. Kural motoru açıklanabilir, sürümlü ve test edilebilir olmalıdır; dil modeli karar verici olmaz.

### Mahremiyet

İlk prototipte isim/hesap/teşhis gerekmez. Kullanıcı ekranda yalnız o oturum için “gluten uyarılarını göster” gibi bir filtre seçebilir. Filtre, tarama geçmişiyle birlikte sunucuya, analitiğe veya blockchain'e gönderilmez. Hesapsız kullanımda dahi sağlık çıkarımı doğurabilecek bağlantılar oluşturulmaz. Oturum bitince bellek, ekran ve geçici bilgiler temizlenir. Sağlıkla ilgili kimliği belirlenebilir veriler özel nitelikli kişisel veri kapsamına girebilir. [S6]

## 14. Geri çağırma, ihlal ve tüketici işlemleri

- Olay ID, bildiren yetkili kuruluş, bildirim zamanı, kapsam ve gerekçe (P0).
- Etkilenen ürün/lot/seri, coğrafi alan, tarih aralığı, durum ve talimat (P0).
- Girdi lotundan ileri doğru etkilenmiş bütün çıktı lotlarının bulunması; müşteriden geriye doğru kaynakların bulunması (P0).
- Karantina, sevk durdurma, raftan çekme, iade, imha ve kapanış olayları; miktarlar (P0-P1).
- Yanlış etiket, sahte/çoğaltılmış kod şüphesi, bozuk ambalaj, eksik veri ve tüketici bildirimi (P1).
- Bildirimin doğrulanma/inceleme durumu, yanlış bildirimin düzeltilmesi (P1).

Tüketici şikâyeti kanıtlanmış ihlal diye sunulmaz. Geri çağırma kaldırılırsa önceki karar silinmez, yeni durum ve yetkili kaynak eklenir.

## 15. Blockchain ve kayıt bütünlüğü verileri

**Zincir üstü adaylar:** olay kimliği, rastgele/örtük kayıt referansı, kanonik içerik özeti, şema sürümü, yetkili kurum/anahtar referansı, düzeltme bağlantısı, işlem/blok kimliği. Çok sayıda olayda P2 olarak Merkle kökü ve dahil olma kanıtı düşünülebilir; ilk sürümde olay başına özet daha basittir.

**Zincir dışı:** tam olay içeriği, ürün/lot grafı, belgeler, ham sensör serileri, ticari sözleşmeler, fiyatlar, kişisel veriler. Kamuya açık ve gizli alanların farklı doğrulanabilir görünümleri gerekir. Gizli tam kaydın hash'ini yayımlamak, açık özetin o kayıttan doğru türetildiğini tüketiciye tek başına kanıtlamaz.

**Hiç tutulmaması önerilenler:** tüketicinin teşhisi, T.C. kimlik numarası, kişisel ilaç listesi, isimle bağlı tüketim geçmişi. Bunlar hash'lenerek de zincire gönderilmez.

Tam veri için özet algoritması, kanonik JSON yöntemi, Unicode/sayı/tarih temsili ve alan sürümü açıkça belirlenir. Özet, sayısal değerleri daha önce yuvarlanmış ekran metninden üretilmez. İmza kimliği ve anahtarın olay zamanındaki yetkisi doğrulanır. Düşük çeşitlilikte hassas alanlar yalın hash ile gizlenmiş sayılmaz.

Doğrulama ekranında ayrı durumlar gösterilir: **beyan eden belli mi**, **imza geçerli mi**, **özet eşleşiyor mu**, **zincirde kesinleşmiş mi**, **bağımsız kanıt var mı**, **kayıt güncel mi**. Tek bir “blockchain onaylı/güvenli” rozeti kullanılmaz.

## 16. Veri kalitesi, birimler ve bağlantı kuralları

1. Kimlikler kuruluşlar arasında çakışmaz; lot kodu tek başına küresel anahtar değildir.
2. Zamanlar UTC ve kaynak ofsetiyle tutulur; olay ve sisteme geliş zamanları ayrıdır. Geç kayıt engellenmez, görünür kılınır.
3. Miktarlar ondalık hassasiyetle; para ve kritik miktarlar ikili kayan noktayla karşılaştırılmaz.
4. Her ölçüm birim, yöntem ve kalite durumu taşır. İzin verilen dönüşümler tanımlanır.
5. Giriş lotu olmayan dönüşüm, eksi miktar, imkânsız tarih ve yetkisiz yazım reddedilir veya incelemeye alınır.
6. Aynı istek tekrar gelirse idempotency anahtarıyla çift olay oluşmaz.
7. Reçete/etiket değişince yeni sürüm açılır; eski parti yeni sürüme sessizce bağlanmaz.
8. Sertifika kapsamı, süresi ve revizyonu kontrol edilir; resim yüklemek tek başına doğrulama değildir.
9. Bilinen fiziksel zincir boşlukları açıkça gösterilir; olmayan taşıyıcı/durak üretilmez.
10. Bütünlük kontrolü geçmişin eksiksiz olduğunu tek başına kanıtlamaz. İki taraflı teslim, beklenen olay kontrolü ve bağımsız denetim gerekir.
11. Tüketici sorgusu erişim filtresinden geçer; gizli alanlar yalnız arayüzde saklanmaz.
12. Her türetilmiş sonuç kullanılan kayıt sürümlerine bağlanır; yeni kaynak gelince yeniden hesaplanabilir.

## 17. Türetilmiş bilgiler

| Gösterge | Hesap girdileri | Sınır |
|---|---|---|
| Geçen süre | üretim/hasat ve değerlendirme zamanı | ürünün tazeliğinin doğrudan ölçümü değildir |
| Yolculuk süresi | teslim/taşıma aralıkları | eksik olay varsa kısmi sonuç |
| Toplam mesafe | doğrulanmış rota veya açıkça etiketli tahmin | GPS yokken gerçek rota diye sunulmaz |
| Soğuk zincir özeti | ölçüm serisi, kapsam, ürün özel sınır | ölçümsüz aralıklar ayrıca gösterilir |
| İzlenebilirlik kapsamı | beklenen ve bulunan zorunlu bağlantılar | yüzdelik kalite/güvenlik puanı değildir |
| Geri çağırma kapsamı | girdi-çıktı grafı ve sevkler | kayıp bağlantı varsa sonuç eksik olabilir |
| Porsiyon besinleri | aynı temelde besin ve porsiyon miktarı | farklı temeller doğrudan çarpılmaz |
| Karbon/su ayak izi | faaliyet, miktar, faktör sürümü ve sistem sınırı | P2; ölçüm ve tahmin ayrı; kanıtsız rozet yok |

## 18. Kioskta bilgi katmanları

30 Kasım uygulama kararı: sentetik demo QR kodu yalnız `FC-BIS-001-A` biçiminde parti kimliği taşır. Ürün içeriği, sağlık uyarıları, geçmiş ve kanıt QR içine gömülmez; yerel veri kaydından lot kimliğiyle getirilir. Demo kimliği GS1/GTIN değildir. Gerçek ürün etiketinde standart kimlik stratejisi ayrıca tasarlanacaktır.

Bu, görsel tasarım değil bilgi önceliği önerisidir:

1. Ürün ve lotun doğruluk durumu; varsa aktif geri çağırma ve seçilen içerik uyarıları.
2. İçerik, porsiyon, besin verileri ve son güncellenme; bilinmeyen alanlar.
3. Tarla/çiftlik → üretim → taşıma/depo → market özeti; karışımlarda birden fazla kaynak.
4. Her adımın kim/ne zaman/nerede bilgisi ve yayımlanabilir kanıtı.
5. Kayıt bütünlüğü ayrıntısı, doğrulama kapsamı ve çelişkiler.

Bütün ayrıntıyı ilk ekrana yığmak yerine kullanıcı açtıkça ayrıntı sunulur. Büyük yazı, dokunulabilir hedefler, renk dışı uyarı anlatımı ve otomatik oturum temizliği gerekir. Kiosk genel ürün bilgisini sağlık filtresi seçmeden de gösterebilir.

## 19. İlk prototip için veri senaryoları

Öneri: ayrıntılı model için çok bileşenli **paketli bisküvi**; taşıma sensörü senaryosu için küçük bir **yoğurt** örneği. Bisküvi kullanıcı tarafından olumlu karşılandı. Yoğurt yalnız isteğe bağlı ikinci örnektir; demo için zorunlu değildir. Veriler hayalî kurum/lotlar ve açıkça örnek olarak işaretli belgelerle hazırlanacaktır.

| Senaryo | Amaç | Beklenen davranış |
|---|---|---|
| Eksiksiz bisküvi lotu | un/yağ/şeker gibi birden fazla girdiyi göstermek | her girdi kendi kaynağına açılır |
| İki un lotunun birleşmesi | çoktan çoğa soy ağacı | kaynaklar tek bir tarla diye birleştirilmez |
| Çıktının bölünmesi | farklı marketlere giden alt partiler | üst partiden hepsine erişilir |
| Gluten/süt içeren ürün | açıklanabilir uyarı | bileşen ve kural kaynağı görünür |
| Yalnız “içerebilir” beyanı | kesin/olası ayrımı | çapraz temas ifadesi korunur |
| Eksik alt bileşen | belirsizlik | güvenli sonucu verilmez |
| Diyabet bilgi görünümü | porsiyon ve karbonhidrat | genel tüketim yasağı üretilmez |
| Yoğurtta sensör kesintisi | eksik zaman serisi | boşluk görünür, kesintisiz uyum iddiası yok |
| Girdi lotu geri çağırma | ileri/geri sorgu | bağlı çıktı ve sevkler bulunur |
| Sentetik hammadde kalite vakası | `RiskCase` ile kök lotu ve nedeni sabitlemek | kaynak girdi lotundan erişilen bitmiş partiler, marketler ve kanıt kimlikleri deterministik listelenir; gerçek risk iddiası üretilmez |
| Kodda lot yok | ürün/parti ayrımı | kesin parti geçmişi açılmaz |
| Veritabanı kaydı değiştirme | hash doğrulama | bütünlük uyumsuzluğu gösterilir |
| Yetkili düzeltme | geçmişi korumak | eski kayıt ve yeni düzeltme birlikte bulunur |
| Zincir kapalı/işlem bekliyor | kesinleşme ayrımı | doğrulandı rozeti verilmez |
| Oturumun bitmesi | ortak cihaz mahremiyeti | önceki filtrenin izi sonraki kullanıcıya kalmaz |

## 20. GraphRAG için ek veriler

Kullanıcı GraphRAG entegrasyonu istedi. Mevcut veri alanları korunur; FoodGraph ilişkileri ve belge erişimi için ek kayıtlar gerekir. Ayrıntı: [FoodGraph ve GraphRAG](06-foodgraph-ve-graphrag.md).

- Belge parçaları: belge/sürüm kimliği, parça kimliği, sayfa/bölüm veya metin aralığı, içerik özeti, ürün/lot/reçete kapsamı.
- İlişki kanıtı: kaynak olay, geçerlilik zamanı, erişim sınıfı, beyan/çıkarım ayrımı, inceleme durumu.
- İndeks: graf snapshot, kaynak veri seti, embedding/indeksleme yöntemi ve sürümü, oluşturulma zamanı ve güncellik durumu.
- Cevap izi: genel soru türü, ilgili lot, bulunan kayıt/parça kimlikleri, graf yolu, model/prompt/kural sürümü, cevap destek kontrolü, gecikme ve maliyet. Sağlık filtresi ve kişisel sohbet geçmişi kaydedilmez.
- Üretim hattı: olay-hat bağı, üretim sırası/zamanı, temizlik kaydı ve doğrulama kapsamı. Aynı hatta üretim tek başına alerjen varlığının kanıtı olmaz.

Bu alanlar öneridir; gerçek LLM veya embedding seçimi yapılmadı.

## 21. Demo öncesinde netleştirilecekler

- Üç hayalî bisküvi ve altı parti için hangi ek lot/olay senaryoları gösterilecek?
- Sentetik veri setinin boyutu, sabit başlangıç durumu ve demo sıfırlama davranışı ne olacak?
- Çalışma 2204-A'dır (3 Aralık, D19); hedef çağrı takvimi hangisi?
- Raspberry Pi işletim sistemi, webcam/dokunmatik model ve gerçek cihazdaki QR okuma koşulları neler?
- Hangi kuruluş kendi imza anahtarını ve ileride kendi düğümünü yönetecek?
- Sağlık kurallarının içerik incelemesini hangi nitelikte uzman yapabilecek?

Bu yanıtlar analizin hazırlanmasını engellemez; uygulama kapsamını ve doğrulama iddialarını belirler.

## Geniş sentetik veri aşaması

Ürün, reçete sürümü, parti, numune, analiz sonucu ve rapor sürümü birbirinden ayrılacak. 30 Kasım 2026 itibarıyla geniş katalogda uygulanan alanlar: ürün `recipe` (malzeme + oran) ve `recipe_version`; bitmiş parti `product_id`, `facility_id`, `production_line_id`, `recipe_version`; ayrı `production_line` düğümü; hammadde partisinde `material`, `quantity` + `unit`; girdi/sevkiyat kenarlarında `quantity` + `unit`; analiz kaydında `sample_id`, `lab_id`, `report_id`, `report_version`, `parameter`, `method`, `unit`, `loq`, `result_status` (`quantified`/`not_detected`/`not_measured`), `value`, `sampled_on`, `threshold=null`, `threshold_basis=none_defined`. Kökeni belgelenmemiş hammadde partisi `origin_status=undocumented` taşır. Ayrıntı [ürün kataloğunda](08-sentetik-urun-katalogu.md). Ölçek, üretici komutu, deterministik seed ve veri kabul ölçütleri [güncel iş paketinde](09-guncel-durum-ve-sonraki-asama.md) tanımlanır. Mevcut etiket besin beyanları ölçülmüş laboratuvar sonucu değildir.
