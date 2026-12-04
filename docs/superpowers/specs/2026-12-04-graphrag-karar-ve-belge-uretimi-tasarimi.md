# GraphRAG kararları, gerçekçi belgeler ve yıldız graf — tasarım

Tarih: 4 Aralık 2026. Durum: **kullanıcı onayladı (4 Aralık)**; kontrolcü sorularına verilen cevaplar §11'de (asistanın kararları işaretli).
Referans görsel: [assets/2026-12-04-referans-gorsel.png](assets/2026-12-04-referans-gorsel.png) (kullanıcının paylaştığı yıldız graf ve "GIDA360 AI" kartı).
İlgili: [docs/09](../../09-guncel-durum-ve-sonraki-asama.md) (devir notu), [docs/11](../../11-graphrag-mimarisi.md) (GraphRAG), [docs/05](../../05-kararlar-ve-calisma-duzeni.md) (D23, D25, D26).

## 1. Amaç ve neden

TÜBİTAK 2204-A projesinin en güçlü kısmı GraphRAG olacak (kullanıcı). Kullanıcının istediği üç şey:

1. **Kioskta kararı GraphRAG versin.** "Çölyak hastasıyım, yiyebilir miyim?" gibi bir profil sorusunun karar başlığı ("Glutensiz olduğu doğrulanamadı"), açıklaması ve "Cevabın dayandığı kanıtlar" listesi GraphRAG'in ürünüdür; bugünkü kural motorunun yerine geçer (kullanıcının örnek görselindeki "GIDA360 AI" kartı).
2. **Sentetik belgeler gerçekçi olsun.** Göstermelik olsa da antetli, tablolu, numaralı, kaşeli PDF'ler; kioskta ve sunumda inandırıcı dursun.
3. **QR okutulunca görseldeki yıldız graf görünsün:** ortada ürün + parti, çevresinde hammadde, üretici, üretim hattı, analiz raporu, market, alerjen, alerji profili; renk göstergesiyle (Hammadde, Kurum, Belge, Sağlık riski, Üretim); diğer ayrıntılarla birlikte.

LLM API'si yalnız bir kez, verileri/cevapları üretmek için gerekiyordu. Gemini ücretsiz katmanı (günde 20 istek, sık 503) bunu taşımadı. Kullanıcı kararı: **API'yi şimdilik atla, üretimi bu geliştirme oturumunda Claude Opus 5.5 (Claude Code alt ajanları) yapsın**; yapı API gelince aynen çalışsın.

## 2. Hedefler

- G1. Her raf partisi × 8 profil (16 × 8 = 128) için LLM'in **graf bağlamından kendisi çıkardığı** karar seviyesi + en çok 3 kaynaklı cümle + kanıt listesi, önbellekte.
- G2. Her LLM kararı iki denetimden geçer: (a) kaynak doğrulayıcı (`rag.validate`), (b) **kural motoru denetimi**: LLM'in seviyesi kural motorunun seviyesiyle aynı olmalı. Geçemeyen karar kioskta gösterilmez; rapor için kaydedilir (seçenek A, kullanıcı onayı 4 Aralık).
- G3. Raf veri setindeki her belge kaydı için gerçekçi içerik + PDF + kioskta gösterilecek sayfa görüntüsü.
- G4. Ürün ekranında yıldız graf; profil seçilince kararın dayandığı düğüm/kenarlar vurgulanır.
- G5. A/B/C karşılaştırması (yalnız LLM / klasik RAG / GraphRAG) aynı üretim yoluyla çalıştırılır; seviye doğruluğu, kanıt geri çağırma, doğrulayıcıdan geçme, yasak ifade ölçülür → docs/11 ve rapor.
- G6. Üretim "sağlayıcıdan bağımsız" bir dosya alışverişiyle yapılır: aynı işler ileride `--provider gemini|anthropic|openai` ile API'ye de verilebilir.

## 3. Hedef dışı (bu iş paketinde yok)

- Küresel GraphRAG / "Raf geneli" ekranı (docs/09 adım 3) — sonraki paket.
- Kioskta canlı LLM çağrısı, serbest metin soru.
- Blockchain'in kioskta gösterilmesi; 7" ekran denemesi; otomatik başlatma.
- Gerçek ürün–QR eşlemesi (docs/09 adım 6).

## 4. Anti-hedefler (teknik olarak çalışsa bile başarısızlık sayılır)

- Ekranda "güvenli", "yiyebilirsiniz", "risk yok" ya da tıbbi tavsiye.
- Kural motoruyla çelişen bir LLM kararının kioskta görünmesi.
- Gerçek bir marka/kuruluşu çağrıştıran ad, logo veya belge numarası biçimi; üzerinde "sentetik" ibaresi olmayan belge (D24).
- Kioskun ağa ya da bir API anahtarına bağımlı hâle gelmesi; Pi'de belirgin yavaşlama.
- Senaryoların (hangi hatta ne üretildi, hangi belge eksik, hangi tarih) LLM tarafından değiştirilmesi. Gerçekler üretici koddan gelir; LLM yalnız dil ve biçim yazar.

## 5. Kısıtlar

- Raspberry Pi 3B (1 GB), PyQt6, 800×480 tasarım tabanı, ekranlar kaymaz, uzun içerik sayfalanır (D22). Pi düşük voltajda kısılıyor; ağır işler Pi'de yapılmaz.
- Kiosk ağsız (D23). PDF işleme Pi'de yapılmaz; PDF'ler ve sayfa görüntüleri bu bilgisayarda üretilip kopyalanır.
- Senaryo iskeleti deterministik üretici (`foodchain.shelf`) olarak kalır (D16); A/B/C altın cevapları bu tasarımdan gelir.
- Doğrudan `main`, küçük commitler, belgeler aynı committe (docs/05).
- Anahtar/sır depoya girmez (`.env` yok sayılıyor).

## 6. Yaklaşımlar

| | Nasıl | Artı | Eksi | Karar |
|---|---|---|---|---|
| **A. Claude Code toplu üretim** | Bağlamlar dosyaya yazılır; Claude Opus 5.5 alt ajanları her işi yalnız verilen metinle cevaplar; cevaplar dosyadan alınıp doğrulanır | API faturası yok; en güçlü model; aynı yol API'yle de çalışır | Alt ajanlar araç kullanabildiği için "körlük" talimata dayanır; rapor sınırlılığı | **Seçildi** (kullanıcı, 4 Aralık) |
| B. Yerel model (Ollama 7–8B) | Bu bilgisayarda model | Tam çevrimdışı | 7 GB RAM / GTX 1050; Türkçe ve çok adımlı akıl yürütme zayıf; çok ret | Elendi |
| C. LLM'siz şablon | Belgeler şablondan, kararı kural motoru verir | Tam deterministik | Şablon kokar; "kararı GraphRAG verir" fikrinden geri adım | Elendi |
| Gemini ücretsiz katman | API | $0 | Günde 20 istek, 9 çağrının 6'sı 503/zaman aşımı | Elendi; sağlayıcı kodda kalır |

Karar sahibi konusunda kullanıcı **A seçeneğini** seçti: kararı LLM verir, kural motoru denetler; çelişen karar gösterilmez.

## 7. Tasarım

### 7.1 Toplu iş alışverişi (`foodchain.rag.batch`, yeni)

```
export  →  data/batch/<run>/jobs.jsonl        her satır: {job_id, kind, system, user, digest, meta}
üret    →  data/batch/<run>/outputs/<job_id>.json   (Claude Code alt ajanları  YA DA  --provider X)
import  →  doğrula + denetle → data/answers/<dataset>.json, data/eval/results-<run>.json, data/docs/…
```

- `kind`: `decision` (G1), `eval` (G5), `document` (G3).
- `python -m foodchain.rag.batch export --kind decision|eval|document [--run AD]`
- `python -m foodchain.rag.batch run --run AD --provider gemini|anthropic|openai` (API gelince; mevcut `complete()` yöntemini kullanır)
- `python -m foodchain.rag.batch import --run AD`
- `data/batch/<run>/manifest.json`: üretici (ör. `claude-code / claude-opus-5-5`), tarih, istemlerin SHA-256'sı, protokol notu. Bu klasör depoya girer (raporun kanıtı).
- Mevcut `rag.cache build` ve `rag.evaluate` bu modülün üstüne taşınır; davranışları korunur.

**Alt ajan protokolü (A):** Her alt ajana 8–16 işin metni doğrudan mesajda verilir; talimat: "Hiçbir araç kullanma, dosya okuma; yalnız bu metinle, istenen JSON'u döndür." Ajan JSON'u mesajında döndürür, ana oturum `outputs/` altına yazar. Ajanlara depo yolu, altın cevap ya da kural motoru kararı verilmez. Bu protokol manifest'e ve raporun sınırlılıklarına yazılır.

### 7.2 LLM kararı ve kural motoru denetimi (G1, G2)

- Yeni `DECISION_PROMPT`: bağlamda kural motoru kararı **yoktur** (değerlendirmedeki `_render_eval` gibi). LLM şunu döndürür:
  `{"level": "contains|possible|unverified|no_finding|certified|info", "headline": "...", "sentences": [{"text", "cites"}], "evidence": ["F3", "C1", …]}`
  Helal profili için seviyeler `certified|unverified|…`, diyabet/genel bakış için `info` (analysis.py'deki seviye kümeleri aynen).
- `import` adımı: (1) `validate.check` — kaynaksız cümle, bilinmeyen numara, kayıtta olmayan sayı, yasak ifade, uzunluk; (2) `llm.level == analysis.verdict(lot, profile).level`. İkisi de geçerse `valid: true`. Geçmezse `valid: false` ve ret nedeni (`audit_disagreement` ya da doğrulayıcı kuralları) saklanır; bu sayılar rapora girer.
- Reddedilen iş bir kez yeniden üretilir (ret nedeni istemde belirtilmeden, aynı bağlamla); ikinci ret kalıcıdır.
- **Doğrulayıcı düzeltmesi:** Gemini denemesinde doğru `possible` cevabı `level_conflict` aldı (olumsuzluk kelimesi + "bulaşma ihtimali" aynı cevapta). Kural, cevabın bütününde seviyeyi söyleyen ifade varsa olumsuz cümleyi çelişki saymayacak biçimde gevşetilir; testle sabitlenir.
- **Kioskta gösterim** (`ui/data.py`, `ui/verdicts.py`): önbellekte geçerli ve özeti (digest) güncel bir LLM kararı varsa profil kartı onu gösterir, etiket: **"GraphRAG değerlendirmesi · kayıtlardan yapay zekâ ile çıkarıldı"**. Kanıt satırları LLM'in `evidence` listesindeki olgulardan kurulur (olgu → `source_id` belge, `node_ids` graf düğümü). Yoksa bugünkü kural motoru kartı **"Kayıtlardan otomatik değerlendirme"** etiketiyle gösterilir (geri dönüş). Seviye renkleri, "güvenli yok" kuralı ve "bulgu yok ≠ içermez" notu değişmez (D25).

### 7.3 Gerçekçi belgeler ve PDF (G3)

- **Gerçekler sabit:** her belge kaydı için iskelet `shelf.json`'dan çıkarılır (tür, düzenleyen kuruluş, tarih, parti/hat/tesis, sonuç değerleri, belge no). Belge türleri: hammadde kabul, üretim kaydı, hat geçiş temizliği, laboratuvar analiz raporu, helal sertifikası, sevk irsaliyesi, etiket/alerjen beyanı (son liste builder çıkarır).
- **LLM yalnız dil ve biçim yazar:** `document` işi iskeleti verir, LLM şu JSON'u döndürür: `{"title", "sections": [{"heading", "paragraphs"}], "table": {"columns", "rows"}, "notes", "signatory_role"}`. `import` adımı metindeki her sayı/tarih/parti kodunun iskelette bulunduğunu denetler (yeni gerçek uyduramaz); geçmeyen belge reddedilir ve yeniden üretilir.
- **Saklama:** üretilen içerik `data/shelf-documents.json` (belge kimliğine göre) olarak depoya girer; `shelf.py` iskeleti üretmeye devam eder, yükleyici belge gövdesini bu dosyadaki metinle değiştirir. Böylece belge araması, SHA-256 manifesti ve GraphRAG belge parçaları gerçekçi metni kullanır. **Sıra önemli:** belge metinleri değişince bağlam özetleri değişir; kararlar (7.2) ve A/B/C (7.5) belgelerden **sonra** üretilir.
- **PDF çizimi** (`foodchain.docs_pdf`, yeni; bu bilgisayarda çalışır, `reportlab` geliştirme bağımlılığı olarak eklenir): A4; hayalî kuruluş için koddan çizilen basit logo ve antet; belge no, tarih, sayfa no; tablo; imza ve kaşe alanı (koddan çizilmiş yuvarlak kaşe, hayalî kuruluş adıyla); belge kimliği + SHA-256 özetini taşıyan küçük QR; her sayfada altbilgi **"SENTETİK ÖRNEK BELGE — gerçek bir kuruluşa ait değildir. TÜBİTAK 2204-A prototipi."** ve hafif filigran.
- **Kioskta:** Pi'de PDF işlenmez. Her PDF'in sayfaları bu bilgisayarda PNG'ye çevrilir (`data/docs/<id>/p1.png`…), `document_screen` sayfa görüntüsünü gösterir (sayfalama mevcut pager ile), metin yedek olarak kalır. Çözünürlük 800×480 tabanında okunur olacak biçimde builder seçer.

### 7.4 Yıldız graf (G4)

Ürün ekranının üst/orta bölümü, kullanıcının görselindeki gibi:

```
┌───────────────────────────────────────────────────────────────┐
│ ← Yeni ürün        Mivora Luniva · 200 g      Üretim · SKT    │
├──────────────────────────────────────┬────────────────────────┤
│  [Buğday unu]   [Üretici]  [Süt tozu]│ Alerjen bandı          │
│        ╲           │          ╱      │ İçerir: gluten, süt    │
│ [Analiz]──  ( Ürün · Parti )  ──[Hat]│ Profil kutuları (8)    │
│        ╱           │          ╲      │ [Çölyak][Süt][Fındık]… │
│  [Belge]      [Market]   [Profil]    │ Helal · Kanıt halkası  │
├──────────────────────────────────────┴────────────────────────┤
│ ● Hammadde ● Kurum ● Belge ● Sağlık riski ● Üretim   Yolculuk │
└───────────────────────────────────────────────────────────────┘
```

- Düğüm seçimi GraphRAG bağlam paketinden gelir (genel bakış paketinin olguları ve `node_ids`): en çok 8 çevre düğüm; öncelik: hammaddeler, üretici/tesis, üretim hattı, aynı hatta üretilen riskli ürün varsa o, analiz raporu/sertifika, market. Sığmayanlar "+N" düğümüne toplanır (mevcut lineage davranışı gibi).
- Profil seçilince (ya da profil kartından dönülünce) kartın `evidence` olgularının düğümleri ve merkeze bağlanan kenarları vurgulanır; "Sağlık riski" düğümü (ör. "Süt alerjeni") ve "Alerji profili" düğümü görünür.
- Düğüme dokunmak: belge düğümü → belge ekranı (PDF sayfası); diğerleri → mevcut adım ayrıntısı (`node_screen`).
- Çizim QPainter ile, statik yerleşim (açısal dağılım, sabit yarıçap); animasyon yalnız mevcut ekran geçişleri. 5 aşamalı yolculuk grafı ayrı "Yolculuk" ekranında kalır.
- Ekran sınırları: her şey 800×480'e sığar (mevcut `tests/test_ui.py` kuralı), `ui.crawl` 0 hata.

### 7.5 A/B/C değerlendirmesi (G5)

`rag.evaluate`'in bağlam kurma kısmı korunur; çağrı kısmı 7.1'e taşınır (`--kind eval`). 20 soru × 3 sistem = 60 iş, 7.1'deki kör protokolle. Sonuç tablosu docs/11 §3'e ve rapora; üretici ve protokol tabloya not düşülür. Gemini'nin 3 soruluk ilk denemesi (`data/eval/results-gemini.json`) ek olarak kalır.

### 7.6 Belgeler ve kayıt

- docs/05'e **D27**: karar üreticisi LLM (toplu, Claude Opus 5.5), kural motoru denetçi; çelişen karar gösterilmez. D25'in "LLM seviyeyi değiştiremez" cümlesi D27 ile güncellenir (eski satır silinmez).
- docs/11: boru hattına `batch` ve denetim; rapor için "çevrim dışı toplu üretim" metni ve sınırlılıklar (üretim önceden; alt ajan körlüğü talimata dayalı; veri sentetik).
- docs/01 (belge türleri), docs/02 (yeni modüller), docs/09, CHANGELOG.

## 8. Uygulama sırası

1. `rag.batch` iskeleti + mevcut cache/evaluate'in buna taşınması (davranış aynı, testler geçer).
2. Belge iskeleti çıkarımı + `document` işleri → alt ajanlarla üretim → içerik denetimi → `shelf-documents.json`.
3. PDF + PNG çizimi; kioskta belge ekranı.
4. Doğrulayıcı düzeltmesi; `decision` işleri → üretim → denetim → önbellek; kioskta profil kartı.
5. Yıldız graf ekranı.
6. A/B/C (`eval` işleri) → sonuçlar docs/11'e.
7. Pi'ye kopyalama ve Pi'de deneme (crawl, açılış süresi, ekran görüntüleri); belgeler; commit.

## 9. Doğrulama

- Birim testleri: batch export/import gidiş-dönüşü; denetimin uyuşmayan seviyeyi reddetmesi; belge içeriğinde iskelet dışı sayıyı reddetmesi; doğrulayıcı düzeltmesi; PDF çiziminin duman testi (sayfa sayısı, altbilgide "SENTETİK").
- `ui.crawl`: demo + raf verisinde 0 hata; tüm ekranlar 800×480'e sığar.
- Pi'de: kiosk açılır, QR sonrası ürün ekranı ≤ ~1 s ek gecikme, belge sayfası açılır.
- Rapor sayıları: 128 karardan kaçı ilk denemede / ikinci denemede geçti, kaçı denetimde reddedildi (kural bazında).

## 10. Builder'a bırakılanlar

Belge türlerinin kesin listesi ve her türün alanları; PDF görsel ayrıntıları (yazı tipi, renk, logo biçimi) — D24'e uyduğu sürece; PNG çözünürlüğü; yıldız grafta düğüm öncelik sırasının ince ayarı ve renk tonları (görseldeki göstergeye sadık kalarak); alt ajan başına iş sayısı; dosya adları.

## 11. Kontrolcü soruları ve kararlar (4 Aralık)

Kullanıcı tasarımı onayladı ve kontrolcü sonrası doğrudan başlanmasını istedi; aşağıdakiler **asistanın kararıdır**, kullanıcı değiştirebilir.

1. **Belgelerdeki gerçekçi ayrıntılar (miktar, sıcaklık, nem, plaka, adres, yöntem parametreleri) nereden gelir?** — *Asistanın kararı:* belge iskeletini çıkaran kod, senaryoyu etkilemeyen **süs alanlarını deterministik olarak** üretir (belge kimliğinden tohumlanmış rastgele sayı; ör. teslim miktarı, araç plakası, depo sıcaklığı, numune ağırlığı, kuruluş adresi). Bu alanlar iskelete girer; LLM yine yalnız iskeletteki sayı/tarih/kodu kullanabilir, import denetimi değişmez. `shelf.json` değişmez (senaryolar ve testler sabit kalır); süs alanları belge içeriğiyle birlikte `data/shelf-documents.json` içinde saklanır. Senaryoyu belirleyen değerlerle (temizlik doğrulandı mı, analiz sonucu, sertifika tarihleri) çelişen süs alanı üretilmez: süs alanları yalnız senaryonun hiç değinmediği alanlar için vardır.
2. **Kiosk ve üretim hangi tarihi esas alır?** — *Asistanın kararı:* **sabit gösterim tarihi.** Veri setine `dataset.reference_date = 2026-12-03` eklenir (değerlendirmedeki `TODAY` ile aynı). Kiosk, GraphRAG bağlamı ve kural motoru varsayılan olarak bu tarihi kullanır; `FOODCHAIN_TODAY=YYYY-MM-DD` ile değiştirilebilir. Böylece önbellekteki kararlar takvim ilerledikçe sessizce geçersiz olmaz ve helal senaryoları (peynirde süresi dolmuş belge vb.) sergi gününe kadar aynı kalır. Sergi tarihi belli olunca istenirse tarih kaydırılıp yeniden üretilir.
3. **Raf ürünleri ve senaryolar sergiye kadar donuk mu?** — *Asistanın kararı:* bu paket için **donuk kabul edilir**; ama yeniden üretim olağan bir iş olarak tasarlanır: `batch export` yalnız özeti (digest) değişen ya da çıktısı olmayan işleri yazar, `import` yeniden çalıştırılabilir; gerçek ürün eşlemesi (docs/09 adım 6) sonrası yalnız değişen ürünlerin belgeleri, kararları ve PDF'leri yeniden üretilir.
4. **Profil kutusuna dokununca ne olur?** — *Asistanın kararı:* bugünkü gibi **profil kartı açılır** (sunum akışı değişmez). Kartta küçük bir "Grafta göster" düğmesi vardır; karttan geri dönülünce ürün ekranındaki yıldız graf o profilin kanıt düğümlerini ve kenarlarını vurgulu gösterir, seçili profil kutusu çerçevelenir. "Yeni ürün"e kadar seçim korunur. `ui.crawl` hem kartı hem vurgulu dönüşü dolaşır.
5. **Referans görsel** — depoya eklendi (yukarıdaki bağlantı). Yıldız graf: ortada koyu yeşil daire içinde ürün adı + parti; çevrede yuvarlatılmış dikdörtgen düğümler, kategori rengine göre çerçeve; merkeze ince çizgiler; altta renk göstergesi (Hammadde yeşil, Kurum mavi, Belge mor, Sağlık riski kırmızı, Üretim turuncu); koyu tema.
