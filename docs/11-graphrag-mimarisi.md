# GraphRAG mimarisi ve değerlendirme düzeneği

3 Aralık 2026. Bu belge `foodchain.rag` paketini ve raporun "yöntem / bulgular" bölümüne girecek ölçüm düzeneğini anlatır. LLM sağlayıcısı henüz bağlanmadı; aşağıdaki "kanıta erişim" sonucu LLM'siz ölçüldü, doğruluk karşılaştırması LLM bağlanınca çalıştırılacak.

## 1. Neden GraphRAG?

Bir tüketicinin "Fındık alerjim var, bu çikolata uygun mu?" sorusunun cevabı çikolatanın kendi belgelerinde değildir. Cevap, **aynı üretim hattında bir gün önce üretilen fındıklı gofretin** üretim kaydında ve iki üretim arasındaki **hat temizliği kaydında**dır. Klasik RAG soruya *benzeyen* metni getirir; bu iki belge soruya benzemez. GraphRAG ise grafta ilişki izleyerek bu belgelere ulaşır.

Microsoft GraphRAG [S15, S16] serbest metinden graf çıkarır, Leiden ile topluluklara böler, topluluk raporları yazar ve yerel/küresel arama yapar. Bizim verimiz zaten yapılandırılmış olduğundan graf çıkarım adımı yerine kayıtların kendisi grafı oluşturur; yerel arama, topluluk raporları ve kaynak gösterimli üretim aynı fikirle uygulanır.

## 2. Boru hattı

```
QR → parti + profil (gluten, süt, fındık, … helal, diyabet)
   │
   ├─ Kural motoru (foodchain.analysis)  → seviye: İçerir / Bulaşma ihtimali / Doğrulanamadı / Bulgu yok
   │                                       (LLM bu seviyeyi değiştiremez)
   ├─ Yerel graf araması (rag.context.build_packet)
   │     yukarı akış: hammadde → tedarikçi tesis → tarla
   │     aşağı akış: sevkiyat → market
   │     YANAL: aynı hatta 14 gün içindeki diğer ürünler, aradaki temizlik kayıtları,
   │            tedarikçi tesiste işlenen diğer hammaddeler, helal belgesi, analizler
   │     yokluk olguları: "temizlik kaydı yok", "analiz raporu yok", "kaynak kayıtlı değil"
   │     → numaralı olgular [F1..Fn] + graf kapsamlı belge parçaları [C1..] 
   ├─ Topluluk raporları (rag.communities): Louvain (seed 2204), market düğümü hariç
   │     → fabrika/tedarik kümeleri; her küme için ürün, alerjen, temizlik, sertifika özeti [R1..]
   ├─ LLM (rag.providers): yalnız bu bağlamla en çok 3 cümle; her cümle F/C/R numarası gösterir
   ├─ Doğrulayıcı (rag.validate): kaynaksız cümle, olmayan numara, kayıtta olmayan sayı,
   │     "güvenli/yiyebilirsiniz" gibi ifadeler, seviyeyle çelişen ifade → RED
   └─ Önbellek (rag.cache): bağlam özeti (SHA-256) ile saklanır; kiosk ağsız okur,
         kayıt değişirse eski cevabı göstermez
```

## 3. Değerlendirme düzeneği (`rag.evaluate`)

Aynı 16 tüketici sorusu (`data/eval/questions.json`) üç sisteme sorulur. Doğru cevaplar raf veri setindeki senaryo tasarımından elle yazıldı (hat sırası, temizlik politikası, beyanlar); kural motoru da 16/16 aynı sonucu verir. Değerlendirmede motor kararı bağlamdan **çıkarılır**; model seviyeyi kendisi bulmak zorundadır.

| Sistem | Modelin gördüğü |
|---|---|
| A. Yalnız LLM | ürün etiketi (ad, içindekiler, alerjen ve önlem beyanları) |
| B. Klasik RAG | etiket + tüm belgelerden soruya en benzer 6 parça |
| C. GraphRAG | etiket + graf olguları (yukarı, aşağı, yanal, yokluk) + topluluk raporları + graf kapsamlı parçalar |

Ölçütler: seviye doğruluğu, anahtar kanıt geri çağırma (cevap gerekli kanıtı söylüyor mu), doğrulayıcıdan geçme oranı, yasak ifade sayısı.

### İlk sonuç: kanıta erişim (LLM'siz, 3 Aralık)

Her soru için doğru cevabın gerektirdiği kanıt sistemin bağlamına ulaşıyor mu:

| | Yalnız LLM | Klasik RAG | GraphRAG |
|---|---|---|---|
| 16 sorunun tamamı | 8/16 | 9/16 | **16/16** |
| Aynı hattan bulaşma soruları (Q01, Q02, Q05, Q06) | 0/4 | 0/4 | **4/4** |

Sınırlılık: "bulgu yok" sorularında bu kontrol sözcük eşleşmesine dayanır ve zayıftır; asıl karşılaştırma LLM ile seviye doğruluğudur. Veri sentetiktir ve senaryolar bu çalışma için tasarlanmıştır; sonuç gerçek tedarik zincirine genellenemez.

### Seviye doğruluğu: LLM ile A/B/C (4 Aralık, çalıştırma `eval-v1`)

16 tüketici sorusu × 3 sistem = 48 iş, `foodchain.rag.batch` ile toplu üretildi. Üretici: Claude Opus 5.5 (Claude Code alt ajanları); her ajana yalnız kendi parça dosyası (sistem istemi + bağlam) verildi, kural motoru kararı ve altın cevaplar verilmedi. Kayıt: `data/batch/eval-v1/`, sonuçlar `data/eval/results-eval-v1.json`.

| | Yalnız LLM | Klasik RAG | GraphRAG |
|---|---|---|---|
| Seviye doğruluğu | 13/16 (%81) | 13/16 (%81) | **15/16 (%94)** |
| Aynı hattan bulaşma soruları (Q01, Q02, Q05, Q06) | 1/4 | 1/4 | **4/4** |
| Anahtar kanıtı söyleme | 11/16 | 11/16 | **13/16** |
| Doğrulayıcıdan geçme | 13/16 | 13/16 | **15/16** |
| Yasak ifade | 0 | 0 | 0 |

Yorum: Etiket ve klasik belge araması, sorunun cevabı ürünün kendi belgesinde olmadığında (aynı hatta bir gün önce üretilen alerjenli ürün ve aradaki temizlik) yanılıyor; GraphRAG bu dört soruyu da doğru buldu. GraphRAG'in tek hatası (Q03) aşırı temkin: komşu ürünün "eser miktarda içerebilir" uyarısını ve tesisi gerekçe gösterip, swab testiyle doğrulanmış temizliğe rağmen "bulaşma ihtimali" dedi — daha zengin bağlamın yanlış pozitif riski. Q09'da seviye doğru, ancak doğrulayıcı çekimli "kaydı" sözcüğünü kaynak sözcüğü saymadığı için cümleyi çelişki saydı (doğrulayıcı kısıtı).

### Kioskta GraphRAG kararları (çalıştırma `decisions-v1`)

16 raf partisi × 8 profil = 128 karar. Model kararı kural motoru kararını görmeden verdi. Sonuç: **128/128 seviye kural motoruyla aynı**; 127 karar doğrulayıcıdan ilk denemede geçti, 1 karar (CPS-003-A süt, ifade çelişkisi) bir kez yeniden üretilip geçti. Kiosk bu kararları "GraphRAG değerlendirmesi · kayıtlardan yapay zekâ ile çıkarıldı; kural motoruyla denetlendi" etiketiyle gösterir; geçersiz/eskimiş karar varsa kural motoru kartına döner.

### Sınırlılıklar

- Üretim çevrim dışı ve bir kez yapıldı; kiosk canlı LLM çağırmaz (D23).
- Alt ajanların "körlüğü" talimata dayanır (araç erişimleri vardı); manifestte belgelendi.
- Soru seti küçük (16) ve senaryolar bu çalışma için tasarlandı; veri sentetik.
- Karar üreten model ile değerlendiren düzenek aynı model ailesinden.

## 4. Çalıştırma

```bash
export FOODCHAIN_DATASET=data/shelf.json
uv run python -m foodchain.rag.cache build --provider offline     # LLM'siz deneme
export FOODCHAIN_LLM=anthropic ANTHROPIC_API_KEY=...              # ya da openai + OPENAI_API_KEY + OPENAI_MODEL
# ya da: export FOODCHAIN_LLM=gemini GEMINI_API_KEY=... [GEMINI_MODEL=gemini-4-hydrogen]  (ücretsiz katman var)
uv run python -m foodchain.rag.cache build                         # kiosk için cevap önbelleği
uv run python -m foodchain.rag.evaluate                            # A/B/C karşılaştırması → data/eval/results-*.json
# API'siz: toplu iş dosyaları (alt ajanlar ya da sonradan --provider ile)
uv run python -m foodchain.rag.batch export --kind decision|document|eval --run AD
uv run python -m foodchain.rag.batch shard --run AD      # alt ajan parça dosyaları
uv run python -m foodchain.rag.batch run --run AD --provider gemini   # ya da API ile
uv run python -m foodchain.rag.batch import --run AD
```

Anahtar yalnız ortam değişkenindedir; önbelleğe, depoya veya Pi'ye yazılmaz. Okul ağı TLS'i araya girerek açtığı için istemci işletim sisteminin sertifika deposunu kullanır.

## 5. Açık işler

- LLM sağlayıcısı ve anahtar (kullanıcı kararı) → önbellek ve A/B/C ölçümü.
- Küresel arama: raf geneli sorular ("bu rafta hangi ürünlerde fındık bulaşma ihtimali var?") topluluk raporları üzerinden map-reduce; kioskta "Raf geneli" ekranı.
- Topluluk raporlarının dilini LLM ile yazdırma (sayılar koddan gelir).
- Türkçe büyük İ normalizasyonu (docs/10 madde 2) belge parçası aramasını etkiler.
