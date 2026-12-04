# GraphRAG kararları, gerçekçi belgeler ve yıldız graf — uygulama planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Kioskta profil kararlarını önceden toplu üretilmiş ve kural motorunca denetlenmiş GraphRAG (LLM) kararları olarak göstermek, raf belgelerini gerçekçi PDF'lere dönüştürmek ve ürün ekranına referans görseldeki yıldız grafı koymak.

**Architecture:** Yeni `foodchain.rag.batch` modülü işleri (karar / belge / değerlendirme) JSONL'e yazar; çıktılar ya Claude Code alt ajanlarından ya da `--provider` ile API'den gelir; `import` doğrular, kural motoruyla denetler ve önbelleğe/veri dosyalarına yazar. Belge içeriği `data/shelf-documents.json` içinde tutulur, `app.py` yüklerken evidence gövdesine işler; PDF/PNG bu bilgisayarda `foodchain.docgen.pdf` ile çizilir. Kiosk önbellekteki geçerli kararı ve PNG sayfalarını okur; yıldız graf `foodchain.ui.star` ile çizilir.

**Tech Stack:** Python 3.12, PyQt6, NetworkX, reportlab (geliştirme bağımlılığı), pdftoppm (poppler, sistemde var), pytest, uv.

**Spec:** [docs/superpowers/specs/2026-12-04-graphrag-karar-ve-belge-uretimi-tasarimi.md](../specs/2026-12-04-graphrag-karar-ve-belge-uretimi-tasarimi.md)

## Global Constraints

- Ekranda "güvenli", "yiyebilirsiniz", "risk yok", tıbbi tavsiye yok (`validate.FORBIDDEN`); "bulgu yok" her zaman "içermediğinin kanıtı değildir" notuyla (D25).
- Kural motoruyla seviyesi uyuşmayan LLM kararı kioskta gösterilmez (G2).
- Her PDF sayfasında: `SENTETİK ÖRNEK BELGE — gerçek bir kuruluşa ait değildir. TÜBİTAK 2204-A prototipi.`; kuruluş adları yalnız veri setindeki hayalî adlar (D24).
- Kiosk etiketi (LLM kararı): `GraphRAG değerlendirmesi · kayıtlardan yapay zekâ ile çıkarıldı`; geri dönüş: `Kayıtlardan otomatik değerlendirme`.
- Gösterim tarihi `2026-12-03` (`dataset.reference_date`), `FOODCHAIN_TODAY` ile değiştirilebilir.
- Ekranlar 800×480'e sığar, kaymaz; `ui.crawl` 0 hata; Pi'de PDF işlenmez, yalnız PNG.
- Senaryo gerçekleri `shelf.py`'den; LLM yeni sayı/tarih/kod uyduramaz (import denetimi).
- Doğrudan `main`, her görevde commit, ilgili belge aynı committe; `.env` ve anahtarlar depoya girmez.

## Review Focus

1. Bir ürün için önbellekte karar yok ya da özeti eskimiş → kart sessizce kural motoru kartına döner, etiket `Kayıtlardan otomatik değerlendirme` (Görev 6 testi).
2. LLM çıktısı bozuk JSON / bilinmeyen seviye / olmayan olgu numarası → import reddeder, çökmez, ret nedeni yazılır (Görev 3 testi).
3. Belgenin PNG'si ya da üretilmiş içeriği yok → belge ekranı metin gövdesine döner (Görev 5 testi).
4. Türkçe karakterler (İ, ş, ğ, ı) PDF'te kutu olarak çıkmamalı → TTF yazı tipi; PDF metninde "İçerik"/"ş" aranır (Görev 5 testi).
5. Yıldız grafta aday düğüm çok (>8) ya da çok az (≤2) → "+N" düğümü / boşluksuz yerleşim, ekrana sığar (Görev 7 testi).

---

### Task 1: Sabit gösterim tarihi

**Files:**
- Create: `src/foodchain/clock.py`
- Modify: `src/foodchain/analysis.py` (`product_halal`: `date.today()` → `clock.today()`), `src/foodchain/ui/data.py` (`halal`), `src/foodchain/rag/evaluate.py` (`TODAY` → `clock.today()`), `src/foodchain/shelf.py` (`dataset.reference_date = "2026-12-03"`), `data/shelf.json` (yeniden üret)
- Test: `tests/test_clock.py`

**Interfaces:** Produces `foodchain.clock.today() -> datetime.date` (öncelik: `FOODCHAIN_TODAY` ortam değişkeni → `store.SEED["dataset"]["reference_date"]` → `date.today()`).

- [ ] Test: `test_env_override_wins` (`FOODCHAIN_TODAY=2027-03-01` → `date(2027,3,1)`), `test_dataset_reference_date` (shelf veri setinde `date(2026,12,3)`), alt süreçte `FOODCHAIN_DATASET=data/shelf.json` ile.
- [ ] Çalıştır, FAIL gör.
- [ ] `clock.today()` yaz; çağrı yerlerini değiştir; `uv run python -m foodchain.shelf` ile `data/shelf.json`'u yeniden üret.
- [ ] `uv run pytest -q` → hepsi geçer.
- [ ] Commit `feat: fixed demo reference date for kiosk and generation`.

### Task 2: Doğrulayıcı düzeltmesi (`level_conflict`)

**Files:** Modify `src/foodchain/rag/validate.py`; Test `tests/test_validate.py` (yeni)

- [ ] Test `test_label_negation_with_possible_is_not_conflict`: CIK-001-A/nuts paketinde, cümle "Bu çikolatanın içindekiler listesinde fındık yer almıyor ancak etiketinde eser miktarda fındık içerebileceği belirtiliyor." (cite F2,F4) + "Aynı hatta 5 Kasım 2026 tarihinde fındıklı gofret üretilmiş, bu yüzden bulaşma ihtimali var." (cite F19) → `"level_conflict" not in rules`.
- [ ] Test `test_plain_denial_still_conflicts`: "Bu çikolata fındık içermez." → `level_conflict` var (mevcut davranış).
- [ ] Kural: olumsuz cümle; kaynak sözcüğü (`analiz, rapor, kayıt, belge, beyan, içindekiler, liste, etiket`) ya da `POSSIBLE_WORDS` içeriyorsa çelişki sayılmaz.
- [ ] Testler geçer; commit `fix: validator no longer flags label negations as level conflicts`.

### Task 3: `rag.batch` — iş alışverişi ve karar denetimi

**Files:** Create `src/foodchain/rag/batch.py`; Modify `src/foodchain/rag/providers.py` (`DECISION_PROMPT`), `src/foodchain/rag/cache.py` (giriş biçimi), `src/foodchain/rag/evaluate.py` (`score_row` ayrıştır); Test `tests/test_batch.py`

**Interfaces:**
- `Job(job_id: str, kind: Literal["decision","document","eval"], system: str, user: str, digest: str, meta: dict)`
- `export(kind: str, run: str, only_missing: bool = True) -> Path` → `data/batch/<run>/jobs.jsonl` + `manifest.json` (`{"run","kind","created","producer": null,"prompt_sha256","protocol"}`)
- `run_provider(run: str, provider: str) -> int` (çıktısı olmayan işleri `provider.complete` ile üretir)
- `import_run(run: str) -> dict` (özet: `{"total","valid","rejected_by_rule": {...}}`)
- Karar işi `job_id = f"{lot}|{profile}"`, `meta = {"lot","profile","rule_level"}` (rule_level yalnız meta'da; `user` metninde yok).
- LLM karar çıktısı: `{"level": str, "headline": str, "sentences": [{"text","cites"}], "evidence": [str]}`.
- Önbellek girdisi (mevcut alanlara ek): `"level","headline","evidence","fact_meta": {Fid: {"kind","source_id","node_ids"}}, "audit": {"rule_level","agree"}`; `valid = check.ok and agree and evidence ⊆ packet ids`.
- `outputs/<job_id güvenli ad>.json` dosya adı: `job_id.replace("|","__")`.

- [ ] Testler: `test_export_hides_rule_verdict` (karar işinin `user` metninde "KURAL MOTORU KARARI" yok, meta'da var); `test_import_accepts_agreeing_decision`; `test_import_rejects_level_disagreement` (`rejected_by_rule["audit_disagreement"] == 1`, giriş `valid: false`); `test_import_survives_garbage` (bozuk JSON, bilinmeyen seviye, olmayan `F999` → reddedilir, istisna yok); `test_only_missing_skips_done_jobs`.
- [ ] FAIL gör; uygula (alt süreçte `FOODCHAIN_DATASET=data/shelf.json`, geçici `FOODCHAIN_BATCH_DIR` ile test klasörü).
- [ ] `cache.build` ve `evaluate.run` mevcut testleri geçmeye devam eder.
- [ ] Commit `feat: provider-agnostic batch jobs with rule-engine audit for LLM decisions`.

### Task 4: Belge iskeletleri, süs alanları ve belge içeriği denetimi

**Files:** Create `src/foodchain/docgen/__init__.py`, `src/foodchain/docgen/skeleton.py`; Modify `src/foodchain/app.py` (yüklerken `data/<seed>-documents.json` birleştirme), `src/foodchain/rag/batch.py` (`document` işleri); Test `tests/test_docgen.py`

**Interfaces:**
- `skeleton(evidence_id: str) -> dict` → `{"evidence_id","kind","title","issuer": {"name","address"},"date","facts": {...},"decor": {...},"allowed_tokens": [str]}`; `kind ∈ {raw_material_receipt, production_record, line_cleaning, lab_report, halal_certificate, shipment, facility_record}` (kimlik önekinden: `UN-/HM-`, ürün partisi, `TMZ-`, `RAP-`, `HLL-`, `SEVK-`, `FAB-`).
- Süs alanları `random.Random(evidence_id)` ile; senaryo alanına dokunmaz.
- Belge LLM çıktısı: `{"title","sections":[{"heading","paragraphs":[str]}],"table":{"columns":[str],"rows":[[str]]},"notes":[str],"signatory_role": str}`.
- `content_text(content: dict) -> str` (evidence gövdesi olarak kullanılan düz metin; başlık + bölümler + tablo satırları).
- `check_content(skel: dict, content: dict) -> list[str]` (iskelette olmayan sayı/tarih/parti kodu → hata).
- `data/shelf-documents.json`: `{"dataset","generated_by","documents": {evidence_id: {"skeleton": {...}, "content": {...}}}}`; `app.py` bu dosya varsa `evidence["body"] = content_text(...)`, `evidence["doc_kind"]`, `evidence["has_content"] = True`.

- [ ] Testler: her evidence için `skeleton` bir `kind` verir (83/83); aynı kimlik → aynı süs; `check_content` uydurma "17,4 °C" ya da "BIS-999-Z" için hata verir, iskeletteki değerler için vermez; birleştirmeden sonra `store.one_record("evidence", id)["body"]` üretilen metindir (geçici belge dosyasıyla alt süreçte).
- [ ] Uygula, testler geçer, commit `feat: document skeletons with deterministic decor and content checks`.

### Task 5: Belge üretimi (alt ajanlar), PDF ve PNG, belge ekranı

**Files:** Create `src/foodchain/docgen/pdf.py`; Modify `pyproject.toml` (`reportlab` dev), `src/foodchain/ui/screens.py` (`document_screen`), `src/foodchain/ui/data.py` (`document_pages(evidence_id) -> list[Path]`); Data `data/shelf-documents.json`, `data/docs/<id>/p<n>.png` (PDF'ler `data/docs/<id>.pdf`); Test `tests/test_docgen.py`, `tests/test_ui.py`

**Interfaces:** `render_pdf(evidence_id: str, out: Path) -> Path`; `render_all(out_dir: Path = ROOT/"data/docs", dpi: int = 110) -> int` (PDF + `pdftoppm -png` sayfaları).

- [ ] `batch export --kind document --run docs-v1`; işleri ~10'luk gruplar hâlinde kör alt ajanlara ver (araç yok, yalnız metin); çıktıları `outputs/`a yaz; `import` → `data/shelf-documents.json`; reddedilenleri bir kez yeniden üret.
- [ ] Testler: PDF duman testi (1+ sayfa; metninde altbilgi ve "İ"/"ş" — `pdftotext` ile); belge ekranı PNG varsa resim gösterir, yoksa metin (Review Focus 3); `ui.crawl` 0 hata.
- [ ] PDF düzeni: A4, antet (koddan logo: kuruluş baş harfleri daire içinde), belge no + tarih + sayfa, tablo, imza ve yuvarlak kaşe, kimlik+SHA-256 QR, filigran, altbilgi; DejaVu Sans TTF.
- [ ] `render_all` çalıştır; birkaç PNG'yi gözle kontrol et.
- [ ] Commit (kod + `shelf-documents.json` + `data/batch/docs-v1/`; PDF/PNG depoya girer mi: PNG'ler girer, toplam boyut 20 MB altında kalırsa — değilse `.gitignore` ve rsync ile taşınır).

### Task 6: LLM kararlarının üretimi ve profil kartı

**Files:** Modify `src/foodchain/ui/main.py` (`llm_answer` yeni giriş biçimi), `src/foodchain/ui/verdicts.py` (`verdict_screen`); Data `data/answers/foodatlas-shelf-v1.json`, `data/batch/decisions-v1/`; Test `tests/test_ui.py`

**Interfaces:** Consumes Task 3 önbellek girdisi. `llm_evidence(entry: dict) -> list[analysis.Evidence]` (`fact_meta` → `Evidence(title=olgu metni kısaltılmış, status=kind'e göre: line/cleaning/absence→warn, certificate→info, label→info, analysis→ok, verdict atlanır; evidence_id=source_id; node_ids)`).

- [ ] Belgeler (Task 5) içeri alındıktan **sonra** `batch export --kind decision --run decisions-v1` (128 iş); kör alt ajanlar; `import`; reddedilenleri bir kez yeniden üret; `cache stats`.
- [ ] Testler: geçerli girdi → kartta LLM başlığı ve etiket `GraphRAG değerlendirmesi · …`; özet eskimiş girdi → kural kartı ve `Kayıtlardan otomatik değerlendirme` (Review Focus 1); "Grafta göster" düğmesi ürün ekranına seçili profille döner.
- [ ] Commit.

### Task 7: Yıldız graf

**Files:** Create `src/foodchain/ui/star.py`; Modify `src/foodchain/ui/verdicts.py` (`product_screen` yerleşimi), `src/foodchain/ui/main.py` (`selected_profile` durumu, `show_product(profile: str | None = None)`), `src/foodchain/ui/theme.py` (`STAR_COLORS`); Test `tests/test_star.py`, `tests/test_ui.py`

**Interfaces:**
- `StarNode(id: str, title: str, subtitle: str, category: Literal["ingredient","org","document","risk","production"], node_ids: tuple[str,...], evidence_id: str | None)`
- `star_nodes(lot_id: str, profile: str | None, max_nodes: int = 8) -> tuple[list[StarNode], list[StarNode]]` (gösterilen, "+N"'ye düşen) — Qt'siz, `build_packet(lot,"overview")` olguları + `analysis.verdict`; profil verilince risk düğümü ("<Alerjen> bulaşma ihtimali" vb.) ve profil düğümü eklenir, kanıt düğümleri öne alınır.
- `StarView(QWidget)(th, center_title, center_subtitle, nodes, more, lit: set[str], on_node, on_more)`
- Renkler (referans görsel): ingredient `#2E9E5B`, org `#3B6FD8`, document `#8B5CF6`, risk `#D64545`, production `#E08A1E`; zemin koyu `#101820`, merkez `#1E6B4F` daire.

- [ ] Testler: `star_nodes` CIK-001-A/nuts → risk ve hat düğümü var, ≤8 gösterilen; 2 adaylı ürün → boşluksuz; çok adaylı → `more` dolu (Review Focus 5); ürün ekranı 800×480'e sığar; `ui.crawl` 0 hata; `--shots` görüntüsü gözle kontrol.
- [ ] Commit.

### Task 8: A/B/C değerlendirmesi

**Files:** Data `data/batch/eval-v1/`, `data/eval/results-claude-code.json`; Modify `docs/11-graphrag-mimarisi.md`

- [ ] `batch export --kind eval --run eval-v1` (60 iş), kör alt ajanlar, `import` → sonuç tablosu; docs/11 §3'e tablo + üretim protokolü + sınırlılıklar.
- [ ] Commit.

### Task 9: Belgeler, Pi ve son kontrol

- [ ] docs/05 D27; docs/01 belge türleri; docs/02 modüller; docs/09 devir; CHANGELOG (yapılan/yapılmayan doğrulamalar).
- [ ] Pi'ye rsync (`src tests data/shelf.json data/shelf-documents.json data/answers data/docs`), Pi'de kiosk + crawl + ekran görüntüsü (`grim`).
- [ ] `uv run pytest -q`; bütün değişikliğe tek bir bağımsız inceleme.
- [ ] Commit ve push.
