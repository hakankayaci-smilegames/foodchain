# FoodGraph ve GraphRAG entegrasyon analizi

Tarih: 30 Kasım 2026 — sürüm 0.1 — uygulanmamış öneri ve kaynak değerlendirmesi.

## 1. İncelenen içerik ve kapsam

Kullanıcı GraphRAG entegrasyonu istedi ve ekip arkadaşının paylaşılan sohbetini incelemeye yönlendirdi. Paylaşılan sayfada kullanıcı mesajları okunabildi; asistan yanıtları yüklenmedi ve sonraki tarayıcı erişimi zaman aşımına uğradı. Kullanıcının sonradan verdiği **RAG/GraphRAG açıklaması ve proje başlıkları metninin tamamı** okundu. Bu analiz o metne ve mevcut proje belgelerine dayanır; bağlantıdaki bütün konuşmanın incelendiği iddia edilmez.

Metinde ürün, hammadde, üretici, tesis, alerjen ve parti ilişkileriyle desteklenen bilgi erişimi tarif ediliyor. Ayrı bir “FoodGraph” yazılımının API'si, şeması veya deposu verilmemiştir. Bu belgede **FoodGraph**, projeye ait gıda bilgi grafı bileşeni için önerilen çalışma adıdır; dış ürün entegrasyonu veya kesin proje adı değildir. Metindeki GıdaAtlas AI adı da mevcut FoodChain deposunu otomatik yeniden adlandırmaz.

Korunan gereksinimler: TÜBİTAK prototipi, hayalî ürün/üretim geçmişi, kiosk önceliği, sonradan mobil, bisküvi örneği, gerçek çalışan blockchain doğrulaması ve yalnız main üzerinde GitHub. Python güncel öneridir; henüz kullanıcının kesin dil kararı değildir. Ekip metnindeki 30 ürün bir ölçek örneğidir; bu sohbetin kesin teslim sayısı yapılmaz.

Kullanıcının 30 Kasım'da sağladığı beş mimari görsel bu sürümde tasarım girdisi olarak incelendi. Görsel içindeki ürün/özellik adları ve iddialar kullanıcı tarafından onaylanmış teknik gerçek sayılmaz. “GIDA360” ürün adı/karar motoru etiketi, üç blok şeması, yüzde/puan tabanlı güven skoru ve multimodal GraphRAG görseldeki öneri düzeyindedir; bu depoda uygulanmış özellik değildir.

## 2. Metinden alınan ve netleştirilen fikirler

| Metindeki fikir | Projedeki karşılığı / sınırı |
|---|---|
| RAG kayıtlı belgelere dayanır | ürün/lot kapsamında belge parçaları ve kaynak gösterimi; modelin yalnız bu bilgilere dayanması ayrıca test edilir |
| GraphRAG ilişkileri de araştırır | parti grafı ve belge erişimi birlikte kullanılır; ilişkiler kaynaksız üretilmez |
| Yeni ürün için yeniden eğitim gerekmez | kayıt ekleme, indeksleme ve sürüm güncellemesi gerekir; model fine-tuning ilk gereksinim değildir |
| Ortak hammadde ve hat sorgulanır | lot, zaman ve olay kapsamıyla çok adımlı sorgu yapılır |
| Blockchain belge bütünlüğünü doğrular | özgün kaynağın/ölçümün fiziksel doğruluğunu değil sabitlenmiş içeriğin özet eşleşmesini gösterir |
| Aynı hatta alerjenli ürün üretimi | inceleme ve ek kanıt ihtiyacı doğurabilir; tek başına bulaşma veya tüketim yasağı kanıtı değildir |
| İki ayrı yapay zekâ gerekmez | belge araması ve graf getirmesi aynı cevaplama servisinde birleşebilir |
| Çok modlu / nöro-sembolik / ontoloji başlıkları | gerçek uygulama ve değerlendirme olmadan proje yeteneği olarak yazılmaz |

GraphRAG yöntem ailesi ile Microsoft'un `graphrag` paketi aynı tercih değildir. Microsoft yaklaşımında metinden graf çıkarımı ve topluluk özetleri gibi adımlar vardır; yerel arama, graf verileriyle ilgili belge parçalarını birleştirir. [S15, S16] Bizim yapılandırılmış sentetik kayıtlarımız için aynı paket ve bütün indeksleme hattı zorunlu değildir.

## 3. Bileşen sorumlulukları

### Depodaki gerçek teknik başlangıç noktası (30 Kasım 2026)

Şu an çalışan kodda ayrı `foodgraph` paketi veya GraphRAG servisi yok. `app.py` açılışta `data/demo.json` içeriğini SQLite'taki tek `records(kind,id,payload)` tablosuna yazar; `graph()` bu kayıtları her çağrıda NetworkX `MultiDiGraph` nesnesine dönüştürür. `/api/lots/{id}/trace` `ancestors`/`descendants` ile erişilebilir lot/olay altgrafını döndürür. Kenarlarda `source_id` bulunması zorunludur; kanıt `evidence` tablosundan yüklenir. `kiosk_core.load_passport` bu API fonksiyonlarını aynı süreçte çağırır, geriye/ileri izleri birleştirir ve topolojik sıraya koyar.

Bu, ilişki tabanlı iz sürmenin çalışan demosudur. 30 Kasım geliştirme adımlarında typed `RiskCaseRecord`, deterministik etki hesabı ve belge/retrieval temeli eklendi. `DEMO-RISK-UN-01` sentetik olayı `/api/risk-cases` ve `/api/risk-cases/{case_id}/impact` uçlarıyla okunabilir. Hesap, kaynak hammaddeden NetworkX yönlü grafında erişilen bitmiş ürün partilerini, teslimat noktalarını ve kaynak kanıt kimliklerini çıkarır. `graph_snapshot_id` case + graf içeriğinin SHA-256 özetidir; blokzincir ankrajı değildir. Olay salt okunur ve sentetiktir.

Kanıt kayıtlarından `document_versions` ve `document_chunks` tabloları oluşturulur. Aynı içerik tekrar geldiğinde yeni sürüm açılmaz; içerik değişirse yeni SHA-256 ve yeni sürüm eklenir. SQLite trigger'ları sürüm/parça UPDATE ve DELETE işlemlerini reddeder. `/api/documents` ve `/api/documents/{id}/manifest` manifestleri; `/api/documents/{id}/verify` gövdedeki UTF-8 metni manifestle karşılaştırır. Şimdilik kaynaklar sentetik metin; PDF/görsel dosya deposu veya OCR hattı yoktur. `anchor_status=not_anchored` kalır.

`POST /api/retrieve` sınırlı `question_type` değerine göre lot grafı yollarını bulur, yolun `source_id` kanıt kapsamına sınırlar ve bu kanıt kayıtlarının güncel belge parçalarını leksik olarak sıralar. Retrieval, gövde hash/byte uzunluğunu ve parçanın manifest gövdesinden deterministik üretimini kontrol eder; uyuşmazlıkta parça cevap paketine alınmaz. Dönüş `retrieved_only` olduğunda dahi LLM cevabı üretildiği anlamına gelmez; `generated_answer` boş kalır. Her parça belge sürümünü ve SHA-256 özetini taşır. Henüz vektör/embedding araması, tam iddia-destek doğrulaması, LLM adaptörü veya gerçek risk/geri çağırma yönetimi yoktur. Kiosk GraphRAG durumunu LLM ile tamamlanmış gibi göstermemelidir.

İlk teknik ilerleme için ağır bir graf veritabanı eklemek yerine aşağıdaki sınırları ayrı Python modüllerine ayırmak önerilir:

```text
data/demo.json
    └─ ingestion + schema validation
        └─ canonical SQLite records/events/evidence
            ├─ TraceRepository → parameterized SQL / NetworkX query view
            ├─ EvidenceRepository → versioned documents/chunks
            └─ integrity adapter → hash receipts (later: blockchain)
                    ↓
             GraphRAG query service
                ├─ typed question plan
                ├─ deterministic graph traversal
                ├─ scoped lexical/vector retrieval
                ├─ evidence packet with record IDs and paths
                └─ answer adapter (later LLM) + attribution validation
                    ↓
           API contract → PySide kiosk / future mobile client
```

Prototipte asıl kayıt kaynağı SQLite kalır. NetworkX otorite veri deposu değil, yeniden üretilebilen türetilmiş sorgu görünümüdür. İndeks ve cevapların tam veri görüntüsüne bağlanabilmesi için kaynak veri sürümü ve graf oluşturma sürümü kaydedilmelidir.

#### Retrieval istek/yanıt sınırı

İlk çalışan retrieval sınırı `{lot_id, question_type, question, case_id?}` alanlarıyla `POST /api/retrieve` biçimindedir. Çalıştırılabilir serbest sorgu metni kabul edilmez. `question_type`; `ingredient_origin`, `why_warning`, `shared_facility` veya `risk_impact` kapalı enum değerlerinden biridir. Risk türünde `case_id` gerekir. Servis her türü gözden geçirilmiş graf izleme şablonuna dönüştürür. Bu uç LLM çağırmaz ve cevap üretmez:

```json
{
  "lot_id": "BIS-001-A",
  "question_type": "ingredient_origin",
  "status": "retrieved_only",
  "facts": {"product_name": "Mivora Luniva"},
  "graph_paths": [["TARLA-01", "DEGIRMEN-01", "UN-01", "URETIM-BIS-001-A", "BIS-001-A"]],
  "evidence_ids": ["EV-UN-01"],
  "chunks": [{"document_id": "EV-UN-01", "version": 1, "sha256": "...", "text": "..."}],
  "missing": [],
  "generated_answer": null,
  "graph_snapshot_id": "..."
}
```

`retrieved_only`, yalnız retrieval paketinin hazırlandığını ifade eder. İleride LLM adaptörü ancak model/proje anahtarı sağlandığında devreye girer; yanıt iddiaları `support_chunk_ids` ve `support_path_indexes` ile retrieval paketine bağlanır. `insufficient_evidence`, `conflict` ve `stale_index` ayrı sonuçlardır. Kaynak kimliğinin bulunması tek başına yeterli değildir; iddia kaynağın içeriği ve kapsamıyla desteklenmelidir.

#### Retrieval öncesinde uygulanacak veri değişmezleri

- Her düğüm ve kenarın sabit kimliği ve şema sürümü olur; kenar uçları mevcut düğümlere bağlanır.
- Her iş ilişkisi kaynak olay/kanıt kaydına çözülür. Kaydın ilişkisi beyan, ölçüm, çıkarım veya sentetik olarak işaretlenir.
- Parti dönüşüm olaylarında biliniyorsa girdi/çıktı miktarı ve birimi açıkça tutulur; miktar görsel graf yolundan tahmin edilmez.
- Zamansal kenarlar geçerlilik zamanlarını taşır; düzeltme ve eski kaydın yerini alma geçmişi silerek değil yeni kayıtla tutulur.
- Fiziksel muhafaza, yasal sahiplik, üretim dönüşümü ve belge desteği ayrı ilişki türleridir.
- Graf gezintisi döngü güvenli ve sorgu türü, derinlik, parti, zaman ve erişim kapsamıyla sınırlı olur.
- Vektör/kelime araması açıklayıcı metni daraltabilir; geri çağırmadan etkilenen tüm partileri bulma işini üstlenemez.

Bunlar uygulanması gereken teknik kurallardır; `data/demo.json` veya mevcut genel amaçlı `records` tablosu tarafından bugün garanti edilmez.

### Görsel mimarilerden alınan teknik gereksinimler

Görsellerin uygulanabilir kısımları aşağıdaki gibi daraltıldı:

| Görseldeki yapı | Teknik yorumu | Mevcut durum |
|---|---|---|
| Hammadde → üretim → lojistik → satış | yaşam döngüsünde kaynağı ve kapsamı belli iş olayları | seed grafında kısmi; ayrıntılı olay/taşıma ölçümü yok |
| Ortak gıda veri standardı | aynı sürümlü olay ve referans şemasıyla farklı katılımcıların kayıt girmesi | henüz şema doğrulama ve sürüm yükseltme yok |
| Dosya deposu + SHA-256 + zincir | özgün dosyayı erişim kontrollü zincir dışı sakla; kanonik manifest ve hash'ini zincire sabitle | henüz dosya yükleme veya zincir yok |
| Hammadde riskinin çıktılara yayılması | lot/event grafında ileri yönlü erişim; parti ve sevkiyat kapsamıyla etkilenenleri listele | ileri izleme altyapısı var; RiskCase/Recall ve uyarı durumu yok |
| Vektör deposu + bilgi grafı → GraphRAG | semantik belge getirme ile deterministik lot/olay graf sorgularını aynı kanıt paketinde birleştir | ikisi de yok; NetworkX graf görünümü mevcut |
| Görsel/PDF kayıtları | belge alım hattı: dosya kabulü, MIME/boyut, OCR/çıkarım, insan onayı, kaynak kapsamı, chunk ve hash | yok; belge OCR/vision sonucu ilişkiyi kendiliğinden kanonik graf kenarı yapmamalı |
| Kişiye özel alerjen uyarısı | ürün/lot bilgisi ile kullanıcı tarafından geçici seçilen kaçınılacak içerikleri yerelde eşleştir | henüz yok; profile/sağlık verisini zincire veya LLM'e göndermemeli |

#### Risk vakası / geri çağırma veri sözleşmesi

Hammadde veya ürünle ilgili risk, lot grafının üzerine yazılan bir renk/flag değildir; ayrı kimliği ve yaşam döngüsü olan `RiskCase` kaydıdır. Asgari alan önerisi:

```text
RiskCase(
  id, subject_lot_id, hazard_code, reason, status,
  detected_at, effective_from, effective_until?,
  source_evidence_ids[], rule_version?, created_by, synthetic
)
RiskImpact(case_id, affected_lot_id, path_edge_ids[], impact_kind, computed_at, graph_snapshot_id)
```

Etkilenen lotlar NetworkX/SQL ileri traversalıyla hesaplanır; arama tam kapsamlı olmalıdır, vektör top-k kullanılamaz. Sonuç; hangi hammadde lotundan hangi üretim olayları ve ürün lotlarına gidildiğini, son market/sevkiyat düğümlerini ve her kenarın kanıtını içerir. Kayıt değişince etki listesi yeniden hesaplanır ve `graph_snapshot_id` yenilenir. Market kioskuna yayımlanan durum yalnız etkin, kanıt kapsamı belli ve sürümü güncel bir vaka için gösterilir.

Bu mekanizma bir gıdanın klinik olarak tehlikeli olduğunu otomatik saptamaz. `hazard_code` ve `status` yetkili demo kayıt girdisidir; sistem yalnız kayıtlı olaylara göre etki alanını hesaplar. Görseldeki “3 ürün partisi etkileniyor” gibi sayılar ancak graf sorgusundan elde edildiğinde gösterilmelidir.

#### Belge bütünlüğü ve blockchain manifesti

Dosyanın kendisi ve kişisel/ticari içeriği zincire yazılmaz. Zincir dışı belge deposundaki her immutable belge sürümü için kanonik manifest hazırlanır: `document_id`, `version`, `sha256`, MIME türü, byte uzunluğu, erişim sınıfı, yükleyen kuruluş, alım zamanı ve ilişkili event/lot kimlikleri. Zincire `document_id + version + sha256 + schema_version + issuer_key_id` bağlanır; zincir makbuzu `chain_id`, transaction hash, block number ve confirmation status taşır. Doğrulayıcı dosyanın tekrar hesaplanan SHA-256 özetini ankrajla karşılaştırır.

Hash eşleşmesi “dosya ankrajdan beri değişmedi” der; belgenin doğru, resmi veya kaydın fiziksel dünyada gerçekleşmiş olduğunu kanıtlamaz. Aynı belgede düzeltme yapılırsa önceki hash saklanır, yeni sürüm ve düzeltme bağlantısı eklenir. Ekranda `bekliyor / sabitlendi / uyuşmazlık / doğrulanamadı` durumları ayrılır; genel “güven puanı”na indirgenmez.

### Görseldeki risk skoru ve uygunluk puanının sınırı

Grafiklerdeki dairesel “kanıt yeterliliği” puanı veya sayısal güven puanı için ağırlık, kalibrasyon veri seti, eşik, yanlış pozitif/negatif ölçümü ve uzman onayı sunulmadı. Bu yüzden ilk teknik sürümde puan üretmek yerine kanıt envanteri ve durumları ayrı gösterilir: gerekli kaynak mevcut mu, güncel mi, kapsamla eşleşiyor mu, hash doğrulandı mı, ilişkili beyan/ölçüm mü, çelişki var mı. İleride tek skor araştırılacaksa ağırlıklar ve test kümesi önceden tanımlanmalı, belirsizlik ve başarısız örnekler raporlanmalıdır.

| Bileşen | Sorumluluk |
|---|---|
| Ana veri deposu | sürümlü ürün/lot/olay ve belgeleri saklamak; otorite kayıt kaynağı |
| FoodGraph | bu kayıtlardan türetilen, kaynaklı ve zaman kapsamlı ilişkiler; ileri/geri izleme |
| Belge erişimi | ürün etiketi, reçete özeti, örnek analiz ve hat kayıtlarının ilgili parçalarını bulmak |
| GraphRAG orkestrasyonu | soru ve okutulan lot için ilgili graf yollarını ve belge kanıtlarını birleştirmek |
| Uyarı motoru | sürümlü kurallardan gerekçeli içerik/eksiklik/çelişki sonuçları üretmek |
| Büyük dil modeli | getirilen kanıtı anlaşılır Türkçeyle açıklamak; kayıt veya tıbbi karar üretmemek |
| Blockchain doğrulayıcı | kaynak kayıt/belge için özet, işlem ve kesinleşme durumunu bağımsız kontrol etmek |
| Kiosk | cevapla birlikte kaynak, ilişki yolu, demo ve bütünlük durumunu göstermek |

LLM, FoodGraph ve blockchain aynı şeyi doğrulamaz. Zincire sabitlenmiş metnin model tarafından doğru yorumlanması veya cevabın kanıtlarla desteklenmesi ayrıca denetlenir.

## 4. FoodGraph veri modeli

Mevcut veri sözlüğü korunur. Başlangıç düğümleri: Product, ProductVersion, Lot, Ingredient, Organization, Site, ProductionLine, TraceEvent, EvidenceDocument, DocumentChunk, Allergen, RuleVersion, Recall.

Önerilen ilişkiler:

| İlişki | Anlam / bağlam |
|---|---|
| PRODUCT_HAS_VERSION, VERSION_HAS_LOT | ürün çeşidini reçete/etiket sürümü ve partiden ayırır |
| LOT_INPUT_TO_EVENT, EVENT_OUTPUTS_LOT | gerçek girdi/çıktı ilişkisi; karışım ve bölünme korunur |
| VERSION_HAS_INGREDIENT | sürümlü bileşen ağacı; alt bileşenler kaybolmaz |
| EVENT_AT_LINE, LINE_IN_SITE | üretim olayının hattı ve tesisi; zaman kayıttan gelir |
| EVENT_BY_ORGANIZATION | olayın beyan eden/sorumlu kuruluşu |
| TRANSFER_FROM, TRANSFER_TO | mülkiyet ve fiziksel muhafaza ayrı olay türleridir |
| DOCUMENT_SUPPORTS_RECORD | belgenin tam olarak hangi kayıt ve iddiayı desteklediği |
| CHUNK_IN_DOCUMENT, CHUNK_MENTIONS_ENTITY | parça-belge sürümü ve varlık bağlantısı |
| DECLARED_CONTAINS, DECLARED_MAY_CONTAIN | kesin içerik beyanı ile olası çapraz temas beyanı ayrıdır |
| RECALL_TARGETS_LOT | geri çağırmanın kaynak lot kapsamı |
| CORRECTS_RECORD | düzeltme ve önceki kayıt ilişkisi |

Her kenarda: edgeId, kaynak kayıt/sürümü, belge/parça referansı varsa, geçerlilik zamanı, erişim sınıfı, sentetik işareti, ilişki türü ve inceleme durumu. İlişki çıkarılmışsa yöntem/model sürümü ve inceleme sonucu da saklanır. Sayısal bir model skoru doğruluk olasılığı olarak sunulmaz.

Bütün bilgi grafı döngüsüz olmak zorunda değildir. Döngüsüzlük kısıtı fiziksel lot soy ağacına uygulanır; kurum/tesis/belge ilişkilerinin döngü içermesi farklı bir durumdur.

İlk graf kayıtlı yapılandırılmış veriden deterministik kurulur. Dil modelinin belgeden önerdiği yeni bir ilişki inceleme olmadan otorite kayda veya sağlık kurallarına girmez.

## 5. Yaklaşım seçenekleri

| Seçenek | Avantaj | Maliyet / konum |
|---|---|---|
| SQLite + Python grafı + belge indeksi | mevcut demo sadeliğini korur, kayıtlar ve graf yeniden üretilebilir | küçük veri seti için öneri; algoritmalar ve sürüm eşleşmesi bizim sorumluluğumuzda |
| Neo4j merkezli bilgi grafı | ilişkiler için ayrı sorgu/görselleştirme yaklaşımı | ilave servis ve senkronizasyon; ilk demo için zorunlu değil |
| Microsoft GraphRAG indeksleme hattı | metin merkezli graf ve topluluk araması deneyleri | yapılandırılmış kayıtların yeniden çıkarımı ve maliyet; geniş belge koleksiyonu için alternatif |

Öneri: **Python/FastAPI + SQLite + NetworkX graf görünümü + metin/vektör belge erişimi + LLM adaptörü**. NetworkX MultiDiGraph yönlü, özellikli paralel kenarları temsil edebilir. [S17] Bu, özel graf destekli RAG önerisidir; Microsoft paketinin uygulanmış hali diye adlandırılmaz. Vektör deposu ve embedding modeli henüz seçilmedi; az veri için yerel indeks değerlendirilir. Topluluk özetleri ilk sürümün ön koşulu değildir.

GraphRAG yalnız grafı görselleştirmek değildir: getirilen ilişkiler ve belge parçaları cevap bağlamına gerçekten girmeli, bunun cevaba katkısı karşılaştırmalı ölçülmelidir.

## 6. Önerilen soru-cevap akışı

1. Koddan ürün sürümü ve lot çözülür. Lot yoksa kullanıcıya açıkça bildirilir.
2. Genel soru niyeti ve ilgili varlık belirlenir. İlk demo için sınırlı hazır soru türleri kullanılabilir.
3. Soru türüne göre graf yolu, zaman ve lot kapsamı seçilir; yalnız izinli veriler getirilir.
4. Lot/ürün/sürüm filtresi uygulanmış belge araması yapılır. Benzer isimli başka ürünün belgesi karışmaz.
5. Kaynak kayıtlar, ilişki yolları, belge parçaları, sürümler ve bağımsız bütünlük sonuçları bir kanıt paketine alınır.
6. Gerekli yerde deterministik uyarı/geri çağırma sorgusu çalışır. Bütün etkilenen lotların bulunması top-k belge aramasına bırakılmaz.
7. LLM bu paketten açıklama üretir; her maddi iddia için kaynak/parça veya graf yolu referansı istenir.
8. Kaynak kimlikleri, kapsam, yapısal çıktı ve uyarı sonucuyla çelişki kontrol edilir. Kaynak referansının bulunması tek başına anlamsal destek kanıtı değildir; değerlendirmede ayrıca ölçülür.
9. Kanıt yoksa/çelişiyorsa bu durum söylenir. Sistem hata veya zaman aşımında kaynaklı yapılandırılmış görünümü sunar; hazır metin gerçek LLM cevabı diye gösterilmez.

Ürün/lot sürümü, belge hash'i, graf snapshot'ı ve indeks sürümü eşleşmeden eski arama sonucu güncel diye sunulmaz. Düzeltme sonrası türetilmiş graf ve indeks yenilenir; eski cevap önbelleği geçersizleştirilir. Blockchain'e sabitlenmemiş kaynaklar yalnız açık durum etiketiyle kullanılabilir; bütünlük hatalı kaynak güvenilir cevap bağlamına alınmaz ve kayıt sorunu görünür kalır.

## 7. Bisküvi demo soruları

- “Bu bisküvideki un nereden gelmiş?” → lot → üretim olayı → un lotu → değirmen → buğday lotu → hayalî tarla.
- “Gluten uyarısı neden gösteriliyor?” → reçete sürümü → buğday unu → kaynaklı uyarı kuralı → etiket parçası; son uyarı LLM'nin kararı olmaz.
- “Bu ürün fındıklı ürünlerle aynı hatta mı üretilmiş?” → ilgili üretim olayı ve zaman aralığı → ortak hat kayıtları; kanıt varsa ilişki, yoksa belirsizlik.
- “Bu un partisi geri çağrılırsa hangi ürünler etkilenir?” → deterministik ileri izleme → ilgili lot listesi; LLM yalnız listeyi açıklar.
- “Gösterdiğin belgenin kaydı değişmiş mi?” → hash karşılaştırma servisi; model belgeye bakarak bütünlük tahmini yapmaz.

Ortak hat örneğinde temizlik doğrulaması, üretim sırası/zamanı, çapraz temas değerlendirmesi ve etiket beyanı ayrı kayıtlardır. Ortak hat bilgisi tek başına “fındık içeriyor” sonucuna çevrilmez. Bu belge klinik eşik veya tıbbi risk algoritması tanımlamaz.

## 8. Mahremiyet ve işletim sınırları

Mevcut karar korunur: kişisel sağlık filtresi cihaz oturumunda kalır. İlk GraphRAG demosunda “Bu ürünün alerjenleri neler?” gibi genel sorular önerilir; “ben çölyak hastasıyım” gibi kişisel serbest metni uzak modele göndermek varsayılan davranış değildir. Serbest sohbet eklenirse kişisel veri işleme ve yerel/uzak model kararı ayrıca tasarlanır. Filtre, teşhis ve sohbet geçmişi zincire yazılmaz.

Modele verilen belgeler veri kabul edilir; içlerindeki talimatlar sistem yetkisi değildir. LLM'nin yazma anahtarı veya keyfî SQL/Cypher çalıştırma yetkisi olmaz. Şablonlanmış, salt okunur ve sınırlandırılmış sorgular kullanılır. Erişim filtresi retrieval ve graf genişletmeden önce uygulanır.

Yerel model ve uzak API arasında seçim yapılmadı. Donanım, internet, maliyet ve Türkçe cevap kalitesi ölçülerek seçilir. Uzak API ücreti/anahtarı varsayılmaz; anahtar depoya girmez. Yerel sunucu çalışması çevrimdışı LLM veya blockchain düğümlerinin hazır olduğu anlamına gelmez.

## 9. TÜBİTAK için karşılaştırmalı deney önerisi

Aynı veri, sorular ve mümkün olduğunca aynı model/ayarlarla üç yaklaşım: A) yapılandırılmış graf sorgusu + şablon açıklama, B) yalnız belge RAG, C) graf + belge GraphRAG. LLM katkısı ve graf katkısı ayrı değerlendirilir; GraphRAG'in daha iyi çıkacağı varsayılmaz.

Soru kümeleri: doğrudan içerik, çok adımlı kaynak, ortak hat, geri çağırma, eksik belge, çelişkili sürüm, eski indeks, değişmiş kayıt ve belge içi talimat saldırısı. Önerilen ilk değerlendirme 30–50 Türkçe sorudur; kesin örnek sayısı veya tamamlanmış sonuç değildir.

Ölçütler: doğru varlık/lot bulma, referans ilişki yolunu bulma, geri çağırmada tamlık, kaynakların iddiaları destekleme oranı, desteksiz iddia sayısı, bilinmeyen durumda cevap vermekten kaçınma, uyarı motoruyla çelişki, p50/p95 gecikme, token/maliyet ve indeks yenilenme süresi. Beklenen cevaplar ve kaynak yolları test motorundan bağımsız hazırlanır. API kesintisinde demo davranışı da ölçülür.

## 10. Açık kararlar

Bu belge araştırma ve entegrasyon tasarımıdır. FoodGraph, mevcut Python deposundaki lot grafı/retrieval modülleridir; ayrı bir dış araç entegrasyonu değildir. Leksik retrieval uygulanmıştır; model/embedding seçimi, OpenAI adaptörü, internet/donanım koşulu ve gerçek PDF/görsel belge hattı açık konulardır. Kaynak metindeki çok modluluk, ontoloji ve nöro-sembolik etiketleri otomatik gereksinim yapılmadı. Resim göstermek tek başına çok modlu GraphRAG sayılmaz.

## 11. İlk çalışan sürümden entegrasyon yolu (30 Kasım 2026)

İlk teslimde Python/FastAPI, SQLite, NetworkX ve kiosk çalışır. Üç bisküvi, altı nihai parti ve kaynak kenarları `data/demo.json` içinde sentetiktir. Koddan lot çözme, ileri/geri izleme, risk etki hesabı, append-only sentetik belge sürümü/manifesti ve graf kapsamlı leksik retrieval vardır. Embedding, OpenAI API çağrısı ve LLM cevabı henüz yoktur.

LLM yanıt adaptörüne geçerken kullanıcıdan `OPENAI_API_KEY` (depo dışı ortam değişkeni) ve kullanılacak model adı gerekir. Responses API'ye yalnız `/api/retrieve` paketindeki sınırlı kanıt gönderilir; serbest SQL/graf aracı verilmez. Kişisel sağlık filtresi API'ye gönderilmez. Adapter henüz uygulanmadı; Python paketi veya dış çağrı yapılmadı. Embedding gerekiyorsa model seçimi/ücreti kullanıcıya sorulacak; küçük sentetik corpus için mevcut leksik baseline karşılaştırma tabanı olarak korunur. Model yoksa retrieval paketi ve yapılandırılmış kiosk görünümü çalışmayı sürdürür.

Blockchain entegrasyonunda önce ağ seçimi gerekir (mevcut öneri Besu QBFT, Fabric de açık alternatiftir). Gerçek ankraj için seçilen ağın JSON-RPC adresi/chain ID'si, sözleşme adresi/ABI'si ve işlem imzalayacak kurum anahtarı/rolü kullanıcı tarafından sağlanmalıdır; özel anahtar depoya veya kioska yazılmaz. `AnchorProvider` protokolü ve `AnchorRequest/AnchorReceipt` sözleşmeleri hazırdır; ağ sağlayıcısı henüz uygulanmadı. Dosyanın SHA-256 manifesti zincire girdi olur; özgün içerik zincir dışında kalır. `pending`, `confirmed`, `mismatch` durumları ayrı tutulur. Git yalnız `main` üzerinde sürdürülecek; mimari ve kaynak belgeleri her davranış değişikliğinde güncellenecek.

### Yerel blockchain adımı tamamlandı

30 Kasım 2026 devamında dış ağ erişimi gerektirmeyen tek düğümlü EVM geliştirme ağı eklendi. `AnchorProvider` portunun `LocalEVMProvider` uygulaması, immutable belge/sürüm sözleşmesi, zincirden doğrulama ve makbuz saklama hazırdır. OpenAI adaptörü hâlâ yoktur. Çok kurumlu Besu/Fabric ağı seçimi bu yerel prototipten ayrı karardır; mevcut kurulum bu seçimi kesinleştirmez. Ayrıntılar [yerel blockchain rehberindedir](07-yerel-blockchain.md).

### Geniş katalog önceliği

Bir sonraki teslim LLM bağlantısından önce geniş sentetik katalog ve referans kanıt/soru setidir. İş sırası [güncel durum belgesinde](09-guncel-durum-ve-sonraki-asama.md) tanımlanır. Büyük graf üzerinde yol sayısı/derinlik kesilmesi, yanlış lot, eski belge sürümü ve eksik analiz durumları değerlendirme setinde ayrı ölçülmelidir.

**30 Kasım devamı — uygulanan retrieval değişiklikleri:** yol araması artık hedef lotun ata altgrafıyla sınırlıdır (ilgisiz aşağı akış dallarına girilmez) ve paralel kenarlardan doğan yinelenen yollar ayıklanır. `MAX_PATHS`/`MAX_PATH_DEPTH` sınırına ulaşılırsa `missing` içinde açıkça bildirilir. `ingredient_origin` her izlenen hammadde partisi için köken (farm) arar; bulunamazsa o parti adıyla `missing` notu düşer (küçük fixture'da `SUT-01` artık bu nedenle görünür). `shared_facility`, tedarikçi işleme tesislerini (`facility_role=supplier_processing`) "aynı fabrika" saymaz; hat düğümü varsa `shared_lines` ve `other_lots_on_shared_line` döndürür. Ürün, lot kimliğinden değil `product_id` alanından çözülür. Geniş katalog üzerinde ölçüm ve senaryo sonuçları docs/09'dadır.
