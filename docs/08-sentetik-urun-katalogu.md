# Sentetik ürün kataloğu

**Durum:** Aşağıdaki üç ürün başlangıç setidir ve kullanıcı tarafından yetersiz bulunmuştur. Geniş katalog üretimi henüz yapılmadı; [sonraki aşama](09-guncel-durum-ve-sonraki-asama.md) önceliklidir.

30 Kasım 2026. Katalog `data/demo.json` içinde tutulur. Marka ve kuruluş adları prototip için kurgulanmıştır; marka tescili/benzersizliği araştırılmamıştır. Ürün reçeteleri, tarihler, miktarlar ve besin değerleri sentetiktir.

| Ürün kimliği | Marka | Ticari ad | Açık ürün tanımı | Paket |
|---|---|---|---|---|
| BIS-001 | Mivora | Luniva | Süt tozlu buğday bisküvisi | 125 g |
| BIS-002 | Mivora | Kavrino | Fındık parçacıklı kakaolu bisküvi | 110 g |
| BIS-003 | Tanelio | Pofira | Mısır ve pirinç unlu çıtır bisküvi | 90 g |

Üretici ve marka sahibi Velnora Atıştırmalık Gıda A.Ş.; tarla kuruluşu Hasvera Tarım Kooperatifi, değirmen Tanevra, taşıyıcı Rotiva ve perakendeci Rafelya olarak modellenmiştir. Kuruluşlar `organizations`, markalar `brands` listelerinde kimlikle tutulur. `/api/brands` ve `/api/organizations` bu katalogları sunar. Ürün API'si marka, seri, açık tanım, net miktar, porsiyon, üretici ve besin beyanını taşır. Lot API'sindeki `lot_details` tesis parti kodunu, üretim/TETT tarihini, hat kimliğini ve paket miktarını içerir. Porsiyon hesabı ürünün `serving_g` değerinden yapılır.

Her ürünün A/B partisi vardır. Mevcut BIS-* ve QR kimlikleri korunmuştur. Ürün ve parti adları API üzerinden mevcut kiosk ekranına ulaşır; yeni veri alanlarının tümü henüz ekranda gösterilmez. Aynı üretim tesisinde bulunmak aynı hat kullanımı veya çapraz temas kanıtı değildir. Veri setindeki hat alanı şu an lot metadata'sıdır; FoodGraph'ta ayrı hat düğümü olarak sorgulanmaz.

Besin değerlerinin kaynağı `synthetic_label_declaration` olarak işaretlenir. Bunlar ölçülmüş laboratuvar sonucu veya bir hastalığa uygunluk değerlendirmesi değildir. Pofira'nın alerjen beyanı `incomplete`, tüm ürünlerin çapraz temas incelemesi `not_documented`, tüketim uygunluğu değerlendirmesi `not_performed` kalır. Mısır/pirinç reçetesi üzerinden glutensiz sonucu çıkarılmaz. Gerçek analiz parametreleri, yöntemleri, ölçüm sınırları ve numune zinciri sonraki veri diliminde ayrıca modellenmelidir.

Üretim ve sevkiyat belgeleri artık belirli ticari ürün/parti ve yayıncıya bağlı metinler içerir. Graf yalnız ana girdileri izler; yağ, şeker, kakao gibi yardımcı girdilerin tamamının tedarik geçmişi modellenmemiştir (`traceability_scope=partial_demo`). Bu kapsam eksikliği belgelerde de açıkça yazılıdır.

Belge gövdeleri değiştiği için uygulama açılışında yeni belge sürümleri oluşur. Eski blockchain kaydı silinmez veya yeni metne taşınmaz. Yeni sürüm, yönetim komutuyla ayrıca ankrajlanana kadar `not_anchored` görünmelidir. Bu katalog güncellemesi otomatik zincir yazımı yapmaz.
