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

## 4. Çalıştırma

```bash
export FOODCHAIN_DATASET=data/shelf.json
uv run python -m foodchain.rag.cache build --provider offline     # LLM'siz deneme
export FOODCHAIN_LLM=anthropic ANTHROPIC_API_KEY=...              # ya da openai + OPENAI_API_KEY + OPENAI_MODEL
# ya da: export FOODCHAIN_LLM=gemini GEMINI_API_KEY=... [GEMINI_MODEL=gemini-4-hydrogen]  (ücretsiz katman var)
uv run python -m foodchain.rag.cache build                         # kiosk için cevap önbelleği
uv run python -m foodchain.rag.evaluate                            # A/B/C karşılaştırması → data/eval/results-*.json
```

Anahtar yalnız ortam değişkenindedir; önbelleğe, depoya veya Pi'ye yazılmaz. Okul ağı TLS'i araya girerek açtığı için istemci işletim sisteminin sertifika deposunu kullanır.

## 5. Açık işler

- LLM sağlayıcısı ve anahtar (kullanıcı kararı) → önbellek ve A/B/C ölçümü.
- Küresel arama: raf geneli sorular ("bu rafta hangi ürünlerde fındık bulaşma ihtimali var?") topluluk raporları üzerinden map-reduce; kioskta "Raf geneli" ekranı.
- Topluluk raporlarının dilini LLM ile yazdırma (sayılar koddan gelir).
- Türkçe büyük İ normalizasyonu (docs/10 madde 2) belge parçası aramasını etkiler.
