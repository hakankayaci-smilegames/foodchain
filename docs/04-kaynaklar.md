# Kaynaklar ve doğrulama sınırları

Erişim/inceleme tarihi: 27 Kasım 2026. Öncelik birincil kaynaklara verilmiştir. Bu kayıt bir mevzuata uygunluk veya klinik onay belgesi değildir. Uygulamadaki sayısal sağlık eşikleri henüz tanımlanmamıştır.

| Kod | Kaynak | Desteklediği konu |
|---|---|---|
| S1 | [GS1 EPCIS 2.0](https://ref.gs1.org/standards/epcis/) | Kuruluşlar arası görünürlük olayları ve izlenebilirlik için standart referansı |
| S2 | [GS1 Digital Link URI Syntax 1.7.0](https://ref.gs1.org/standards/digital-link/uri-syntax/1.7.0/) | Ürün tanımlayıcılarının lot/seri niteleyicileriyle URI'de gösterimi |
| S3 | [Tarım ve Orman Bakanlığı: Kodeks](https://www.tarimorman.gov.tr/Konular/Gida-Ve-Yem-Hizmetleri/Gida-Hizmetleri/Kodeks) | Alerjen grupları ve gıda etiketleme kaynaklarına başlangıç |
| S4 | [NIDDK: Treatment for Celiac Disease](https://www.niddk.nih.gov/health-information/digestive-diseases/celiac-disease/treatment) | Çölyakta gluten içermeyen beslenme ve devam eden gluten maruziyeti |
| S5 | [CDC: Carb Counting](https://www.cdc.gov/diabetes/healthy-eating/carb-counting-manage-blood-sugar.html) | Diyabette karbonhidrat miktarı ve porsiyon bilgisinin önemi |
| S6 | [KVKK: Özel Nitelikli Kişisel Verilerin İşlenmesine İlişkin Rehber](https://www.kvkk.gov.tr/Icerik/8184/Ozel-Nitelikli-Kisisel-Verilerin-Islenmesine-Iliskin-Rehber?trk=public_post_comment-text) | Sağlık verisi ve özel nitelikli veri işleme çerçevesi |
| S7 | [TypeScript: React](https://www.typescriptlang.org/docs/handbook/react.html) | TypeScript ve React kullanım desteği |
| S8 | [React Native: Using TypeScript](https://reactnative.dev/docs/typescript) | Mobil geliştirmede TypeScript desteği |
| S9 | [Hyperledger Fabric: Introduction](https://hyperledger-fabric.readthedocs.io/en/latest/whatis.html), [Private Data](https://hyperledger-fabric.readthedocs.io/en/release-2.5/private-data-arch.html) | İzinli kurum ağı ve özel veri yaklaşımı; sürümleri aynı kabul etmeden uygulamada yeniden doğrulanacak |
| S10 | [Besu: QBFT](https://docs.besu-eth.org/private-networks/how-to/configure/consensus/qbft) | İzinli doğrulayıcılar, QBFT ve doğrulayıcı kaybı sınırı |
| S11 | [TÜBİTAK 2204-A resmî program sayfası](https://tubitak.gov.tr/tr/yarismalar/2204-lise-ogrencileri-arastirma-projeleri-yarismasi), [2204-B](https://tubitak.gov.tr/tr/yarismalar/2204-b-ortaokul-ogrencileri-arastirma-projeleri-yarismasi) | Dönem ve okul düzeyine göre resmî başvuru kaynağı |

## Henüz doğrulanmayan noktalar

- 2027 2204-A proje rehberinin PDF bağlantısı resmî sayfada bulundu; bu oturumda PDF getirme zaman aşımı nedeniyle tamamı incelenemedi. Rehberin tamamı incelenmiş veya bütün kurallar doğrulanmış değildir.
- Belirli bir ürünün güncel sayısal gluten, kalıntı, mikrobiyoloji, sıcaklık veya etiketleme sınırları uygulama kuralına dönüştürülmedi. Alan sözlüğündeki limit/kaynak/sürüm alanları bunun içindir.
- Türkiye/AB ve başka ülke etiket tanımları otomatik eşdeğer sayılmadı. Özellikle karbonhidrat temeli uygulamada eşleştirilecek.
- Tam EPCIS/Digital Link uygunluğu, gerçek GTIN yetkisi ve gerçek okuyucu uyumluluğu test edilmedi.
- Pilot üretici, gerçek laboratuvar, klinik içerik uzmanı veya bağımsız düğüm işletmecisi henüz yok.
- Özgünlük için sistematik literatür ve önceki TÜBİTAK proje taraması ayrıca yapılacak. Bu inceleme teknik veri analizi için başlangıç araştırmasıdır.

Kaynaklarda bulunan yetenekler ile projeye önerdiğimiz tasarım kararları ayrıdır. Veritabanı alanları, prototip sayıları, bileşen seçimi ve deney önerileri araştırma sonucunda hazırlanmış mühendislik önerileridir.

## 30 Kasım 2026: dil değerlendirmesi kaynakları

- **S12:** [FastAPI resmî dokümantasyonu](https://fastapi.tiangolo.com/) — Python API ve doğrulama yaklaşımı.
- **S13:** [Rust Book: Ownership](https://doc.rust-lang.org/book/ch04-00-understanding-ownership.html) — Rust'ın ownership/borrowing modeli; proje için öğrenme maliyeti değerlendirmesinin teknik bağlamı.
- **S14:** [web3.py resmî dokümantasyonu](https://web3py.readthedocs.io/en/stable/) — Python'dan Ethereum işlemleri ve sözleşmelerle etkileşim; ağ/sürüm uyumluluğu henüz test edilmedi.

Python önerisi hız karşılaştırması veya kullanıcının kesin seçimi değildir. Sentetik kapsam artık kullanıcı gereksinimidir; gerçek üretici, laboratuvar ve sensör verisi demo için gerekli değildir.

## 30 Kasım 2026: GraphRAG araştırması ve ekip metni

- **S15:** [Microsoft GraphRAG: Local Search](https://microsoft.github.io/graphrag/query/local_search/) — graf verisiyle ilgili belge parçalarını birlikte kullanma.
- **S16:** [Microsoft GraphRAG: Indexing Overview](https://microsoft.github.io/graphrag/index/overview/) — metin çıkarımı, topluluk raporları, embedding ve Python API.
- **S17:** [NetworkX: MultiDiGraph](https://networkx.org/documentation/stable/reference/classes/multidigraph.html) — yönlü, özellikli ve paralel kenarlı graf temsili.
- **S18:** Kullanıcının yapıştırdığı RAG/GraphRAG açıklaması ve GıdaAtlas AI başlıkları metni — proje niyeti ve ekip yaklaşımı için incelendi; bağımsız teknik/klinik doğrulama kaynağı değildir. [İlgili paylaşım](https://chatgpt.com/share/6b0d226d-8d08-83ed-aad5-bf19926f1d40?ogimg=plain). Paylaşım sayfasında kullanıcı mesajları görüldü; asistan yanıtları yüklenmedi. Sonradan verilen metin tamamen okundu; bütün sohbet okunmuş sayılmaz.

Paylaşılan metinde FoodGraph için ayrı araç/depo/API bulunmuyor; bu isim projeye ait bilgi grafı için önerilen çalışma adıdır. Microsoft GraphRAG paketi ile önerilen özel graf destekli RAG uygulaması aynı şey değildir. Kaynak metindeki çok modluluk ve ontoloji başlıkları otomatik özellik kabul edilmedi.

## 30 Kasım 2026: yerel kiosk ve QR kararı

- **S20:** [Python tkinter resmî dokümantasyonu](https://docs.python.org/3/library/tkinter.html) — Tkinter'ın Python'un standart Tcl/Tk GUI arayüzü olduğu ve Unix sistemlerde kullanılabildiği.
- **S21:** [GS1 Digital Link hızlı başlangıç rehberi](https://ref.gs1.org/docs/2024/digital-link-quick-start-guide) — gerçek ürün kimliği ve lotu QR içinde GS1 Digital Link URI yapısıyla taşıma olanağı. Mevcut sentetik kodlar GS1 uyumlu değildir.
- **S22:** [GS1 2D perakende rehberi](https://ref.gs1.org/guidelines/2d-in-retail/1.0.0/) — QR ve Data Matrix seçenekleri ile GTIN/lot taşıma bağlamı.
