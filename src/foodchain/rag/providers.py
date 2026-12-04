"""Answer writers. All return {"sentences": [{"text", "cites"}]} for the validator.

    offline    deterministic sentences assembled from the packet's facts (no network, the baseline
               and the fallback when an LLM answer fails validation)
    openai     OpenAI Chat Completions  (OPENAI_API_KEY, OPENAI_MODEL)
    anthropic  Anthropic Messages API   (ANTHROPIC_API_KEY, ANTHROPIC_MODEL, default claude-sonnet-5-5)
    gemini     Google Gemini API        (GEMINI_API_KEY, GEMINI_MODEL, default gemini-4-hydrogen)

Every network provider exposes complete(system, user) -> text; answer() and the evaluation both go
through it, so a new provider is one class.

Selected with FOODCHAIN_LLM (default offline). Keys are read from the environment only; they are
never written to the cache, the repository or the Pi.
"""

from __future__ import annotations

import json
import os
import ssl

from foodchain.rag.context import Packet, render

SYSTEM_PROMPT = """Sen bir market kioskunda gıda kayıtlarını açıklayan yardımcısın. Kullanıcı ürünü okuttu ve bir profil seçti.
Kurallar:
1. Yalnız verilen GRAF OLGULARI [F..], TOPLULUK RAPORLARI [R..] ve BELGE PARÇALARI [C..] içindeki bilgiyi kullan. Dışarıdan bilgi ekleme.
2. KURAL MOTORU KARARI değiştirilemez. Onu açıkla; daha iyimser ya da daha kötümser bir sonuç çıkarma.
3. Asıl değerin, ürünün kendi belgelerinde olmayan ilişkileri (aynı hatta üretilen başka ürün, aradaki temizlik, tedarikçi tesis, sertifika durumu) bağlamak olduğunu unutma; varsa bunları mutlaka söyle.
4. "Güvenli", "yiyebilirsiniz", "risk yok" gibi ifadeler ve tıbbi tavsiye YASAK. Kayıt yoksa "kayıtlarda bulunmadı" de.
5. En fazla 3 kısa Türkçe cümle, sade dille, ortaokul-lise öğrencisinin anlayacağı biçimde. Ürün kodlarını (HM-..., KMB-HAT-2 gibi) yazma.
6. Her cümlenin sonunda dayandığı numaraları "cites" listesinde ver. Sayıları ve tarihleri yalnız alıntıladığın kayıttaki gibi yaz.
Çıktı yalnız şu JSON olsun: {"sentences": [{"text": "...", "cites": ["F3", "C1"]}]}"""


DECISION_PROMPT = """Sen bir market kioskunun GraphRAG karar yazıcısısın. Kullanıcı ürünü okuttu ve bir profil seçti.
Sana bu ürün için bilgi grafından çıkarılmış GRAF OLGULARI [F..], TOPLULUK RAPORLARI [R..] ve BELGE PARÇALARI [C..] verilir.
Görevin: yalnız bu kayıtlara bakarak profil için KARAR SEVİYESİNİ belirlemek ve kanıtlarıyla açıklamak.

Alerjen profilleri (gluten, süt, fındık/sert kabuklu, yer fıstığı, yumurta) için seviyeler, öncelik sırasıyla:
- contains (İçerir): etiket alerjeni beyan ediyor YA DA kullanılan hammadde partisi alerjenli (ör. buğday unu → gluten) YA DA içindekiler listesinde geçiyor YA DA laboratuvar analizi alerjeni ölçmüş.
- possible (Bulaşma ihtimali): içermiyor ama: etikette "eser miktarda ... içerebilir" önlem beyanı var, YA DA aynı üretim hattında 14 gün içinde bu alerjeni içeren başka ürün üretilmiş ve aradaki temizlik alerjen testiyle (protein/swab) DOĞRULANMAMIŞ (yalnız gözle kontrol, temizlik kaydı yok ya da sıra belirsiz), YA DA hammaddenin işlendiği tedarikçi tesiste bu alerjenli başka hammadde işleniyor. Temizlik alerjen testiyle doğrulanmışsa aynı hat tek başına bulaşma ihtimali sayılmaz.
- unverified (Doğrulanamadı): yukarıdakiler yok ama pakette "glutensiz"/"laktozsuz" gibi bir beyan var ve bunu doğrulayan analiz raporu yok, YA DA ürünün alerjen beyanı eksik.
- no_finding (Kayıtlarda bulgu yok): bunların hiçbiri yok. Bu "içermez" demek DEĞİLDİR; öyle yazma.
Helal profili: certified (ürünü kapsayan geçerli ya da yakında bitecek helal belgesi var) ya da unverified (belge yok, süresi dolmuş ya da ürün belge kapsamında değil).
Diyabet ve genel bakış profilleri: seviye her zaman info; karbonhidrat/şeker değerlerini ya da kayıtların genel özetini anlat.

Kurallar:
1. Yalnız verilen kayıtları kullan; dışarıdan bilgi, tahmin ya da genel kültür ekleme.
2. GraphRAG'in değeri, ürünün kendi belgelerinde olmayan ilişkileri (aynı hatta üretilen başka ürün, aradaki temizlik, tedarikçi tesis, sertifika durumu) bağlamaktır; karar bunlara dayanıyorsa mutlaka söyle.
3. "Güvenli", "yiyebilirsiniz", "tüketebilirsiniz", "risk yok", "sorun yok", "kesinlikle", "doktor", "tedavi" gibi ifadeler YASAK. Kayıt yoksa "kayıtlarda bulunmadı" de.
4. headline: en çok 60 karakter, kararı söyleyen kısa başlık (ör. "Fındık bulaşma ihtimali var", "Glutensiz olduğu doğrulanamadı").
5. sentences: en çok 3 kısa Türkçe cümle, lise öğrencisinin anlayacağı dilde; seviye possible ise cümlelerden biri "bulaşma ihtimali" ifadesini açıkça içersin. Ürün/parti kodlarını (HM-..., LRV-HAT-2 gibi) yazma. Her cümlenin "cites" listesi o cümlenin dayandığı numaralar olsun; sayı ve tarihleri yalnız alıntıladığın kayıttaki gibi yaz.
6. evidence: kararı en çok destekleyen 2-6 kayıt numarası (F/C/R), en önemlisi önce.
Çıktı yalnız şu JSON olsun:
{"level": "...", "headline": "...", "sentences": [{"text": "...", "cites": ["F3"]}], "evidence": ["F3", "F19"]}"""


class ProviderError(RuntimeError):
    pass


def _ssl_context() -> ssl.SSLContext:
    """System trust store: on networks that re-sign TLS (e.g. the school proxy) the OS store holds
    the proxy CA that certifi's bundle lacks."""
    return ssl.create_default_context()


def _extract_json(text: str) -> dict:
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise ProviderError("cevapta JSON yok")
    return json.loads(text[start:end + 1])


class OfflineProvider:
    """Deterministic writer: picks the facts that explain the verdict and joins them, with citations.
    It is the 'template' baseline in the evaluation and the safe fallback in the kiosk."""
    name, model = "offline", "template-v1"

    def answer(self, packet: Packet) -> dict:
        priority = ("verdict", "line", "cleaning", "absence", "supplier", "certificate", "analysis", "label")
        relevant = {"halal": ("verdict", "certificate", "absence"),
                    "diabetes": ("verdict", "label")}.get(packet.question_type, priority)
        picked = []
        for kind in priority:
            if kind not in relevant:
                continue
            for fact in packet.facts:
                if fact.kind == kind and fact not in picked:
                    picked.append(fact)
                    break
            if len(picked) == 3:
                break
        return {"sentences": [{"text": f.text, "cites": [f.id]} for f in picked]}


class OpenAIProvider:
    name = "openai"

    def __init__(self, model: str | None = None):
        self.key = os.environ.get("OPENAI_API_KEY")
        self.model = model or os.environ.get("OPENAI_MODEL")
        if not self.key or not self.model:
            raise ProviderError("OPENAI_API_KEY ve OPENAI_MODEL ortam değişkenleri gerekli")

    def complete(self, system: str, user: str, timeout: float = 60) -> str:
        import httpx

        response = httpx.post("https://api.openai.com/v1/chat/completions", timeout=timeout, verify=_ssl_context(),
                              headers={"Authorization": f"Bearer {self.key}"},
                              json={"model": self.model, "response_format": {"type": "json_object"},
                                    "messages": [{"role": "system", "content": system},
                                                 {"role": "user", "content": user}]})
        if response.status_code != 200:
            raise ProviderError(f"OpenAI {response.status_code}: {response.text[:200]}")
        return response.json()["choices"][0]["message"]["content"]

    def answer(self, packet: Packet) -> dict:
        return _extract_json(self.complete(SYSTEM_PROMPT, render(packet)))


class AnthropicProvider:
    name = "anthropic"

    def __init__(self, model: str | None = None):
        self.key = os.environ.get("ANTHROPIC_API_KEY")
        self.model = model or os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5-5")
        if not self.key:
            raise ProviderError("ANTHROPIC_API_KEY ortam değişkeni gerekli")

    def complete(self, system: str, user: str, timeout: float = 60) -> str:
        import httpx

        response = httpx.post("https://api.anthropic.com/v1/messages", timeout=timeout, verify=_ssl_context(),
                              headers={"x-api-key": self.key, "anthropic-version": "2023-06-01"},
                              json={"model": self.model, "max_tokens": 700, "system": system,
                                    "messages": [{"role": "user", "content": user}]})
        if response.status_code != 200:
            raise ProviderError(f"Anthropic {response.status_code}: {response.text[:200]}")
        return "".join(block.get("text", "") for block in response.json().get("content", []))

    def answer(self, packet: Packet) -> dict:
        return _extract_json(self.complete(SYSTEM_PROMPT, render(packet)))


class GeminiProvider:
    """Google Gemini generateContent (REST). Thinking tokens count against maxOutputTokens, so the
    limit is generous; thought parts are skipped and only the answer text is returned."""
    name = "gemini"
    URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

    def __init__(self, model: str | None = None):
        self.key = os.environ.get("GEMINI_API_KEY")
        self.model = model or os.environ.get("GEMINI_MODEL", "gemini-4-hydrogen")
        if not self.key:
            raise ProviderError("GEMINI_API_KEY ortam değişkeni gerekli")

    def complete(self, system: str, user: str, timeout: float = 90) -> str:
        import httpx

        response = httpx.post(self.URL.format(model=self.model), timeout=timeout, verify=_ssl_context(),
                              headers={"x-goog-api-key": self.key},
                              json={"systemInstruction": {"parts": [{"text": system}]},
                                    "contents": [{"role": "user", "parts": [{"text": user}]}],
                                    "generationConfig": {"responseMimeType": "application/json",
                                                         "maxOutputTokens": 8192}})
        if response.status_code != 200:
            raise ProviderError(f"Gemini {response.status_code}: {response.text[:200]}")
        candidates = response.json().get("candidates") or []
        if not candidates:
            raise ProviderError(f"Gemini boş cevap: {response.text[:200]}")
        parts = candidates[0].get("content", {}).get("parts", [])
        return "".join(part.get("text", "") for part in parts if not part.get("thought"))

    def answer(self, packet: Packet) -> dict:
        return _extract_json(self.complete(SYSTEM_PROMPT, render(packet)))


def get_provider(name: str | None = None):
    name = (name or os.environ.get("FOODCHAIN_LLM", "offline")).lower()
    return PROVIDERS[name]()


PROVIDERS = {"offline": OfflineProvider, "openai": OpenAIProvider, "anthropic": AnthropicProvider,
             "gemini": GeminiProvider}
