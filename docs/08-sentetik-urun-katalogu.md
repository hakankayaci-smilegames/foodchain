# Sentetik ürün kataloğu

**Durum:** Aşağıdaki üç ürün küçük başlangıç fixture'ıdır ve varsayılan veri setidir. Geniş katalog 30 Kasım 2026'da deterministik üreticiyle eklendi; bkz. [Geniş sentetik katalog](#geniş-sentetik-katalog).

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

## Geniş sentetik katalog

30 Kasım 2026. `uv run python -m foodchain.catalog_gen` komutu `data/catalog-large.json` dosyasını üretir (Git dışında; aynı komut aynı dosyayı üretir). Uygulama ve kiosk `FOODCHAIN_DATASET=data/catalog-large.json` ile bu veriyi kullanır; veritabanı otomatik olarak `data/catalog-large.sqlite3` olur, küçük fixture'ın belge geçmişiyle karışmaz. `--check DOSYA` yalnız doğrulama yapar; `--seed`, `--products`, `--lots-per-product` boyutları değiştirir.

Varsayılan çıktı (seed 2204): başlangıç fixture'ındaki 3 ürün aynen korunur ve `featured` işaretlenir, üzerine 8 kurgusal marka (Korvessa, Pelvana, Dorsika, Zentoli, Amarvi, Runelo, Feskara, Olvinta), 4 üretici, 7 ürün ailesi (bisküvi, kraker, gofret, tahıl barı, cips/ekstrüde, kuruyemiş karışımı, kek) ve 60 ürün eklenir. Her ürünün 5 bitmiş partisi vardır (toplam 306). Ürün adları marka + üretilmiş seri adıdır (ör. "Korvessa Relili — Tereyağı aromalı sütlü bisküvi"); marka/seri adlarının tescil veya benzersizlik araştırması yapılmamıştır.

| Varlık | Kimlik biçimi | Not |
|---|---|---|
| Ürün | `GOF-104` | aile kodu + numara; `recipe` ve `recipe_version` taşır |
| Bitmiş parti | `GOF-104-03` | `product_id`, `production_line_id`, `facility_id`, tarih/TETT, paket miktarı |
| Hammadde partisi | `FINDIK-OR-05` | malzeme + tedarikçi + sıra; `quantity` kg |
| Üretim hattı | `HAT-OR-2` | tesise bağlı, hangi ailelerin üretildiği kayıtlı |
| Sevkiyat | `SEVK-GOF-104-03-2` | bölünmüş sevkiyatta parti başına 2 kayıt |
| Analiz | `RAP-GOF-104-03-1-P2` | numune, laboratuvar, rapor, parametre, yöntem, birim, LOQ, sonuç durumu |

Alerjen uyarıları reçetedeki izlenen malzemelerden türetilir. Üç üründe bilerek bir alerjen etikette eksik bırakılmış, `allergen_declaration_status=incomplete` ve `bilgi_yetersiz` ile işaretlenmiştir. Besin değerleri aile aralıklarından üretilir; enerji, beyan edilen makrolardan hesaplanır (tutarlılık için, ölçüm değildir). Analiz sonuçlarında yasal sınır veya uygunluk kararı yoktur; bir partide rapor bulunmaması "güvenli" anlamına gelmez.

Senaryolar `scenarios` listesindedir ve beklenen sonuçları üreticinin kendi üretim günlüğünden alır. Bu sayede `risk.py` kendi çıktısıyla değil, bağımsız bir beklentiyle karşılaştırılır.
