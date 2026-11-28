from google import genai
from google.genai import types

DEFAULT_MODEL = "gemini-2.5-flash"
MAX_INPUT_CHARS = 15000

ANALYSIS_PROMPTS = {
    "Genel Özet ve Ana Noktalar": (
        "Aşağıdaki web metnini analiz et ve Türkçe olarak şu başlıklarla yanıtla:\n"
        "1. Kısa Özet (3-5 cümle)\n"
        "2. Öne Çıkan Ana Noktalar (madde madde)\n"
        "3. Hedef Kitle veya Ana Tema"
    ),
    "Konu, Varlık ve Duygu Analizi": (
        "Aşağıdaki web metnini NLP bakış açısıyla analiz et ve Türkçe olarak şu başlıklarla yanıtla:\n"
        "1. Baskın Konular / Etiketler\n"
        "2. Geçen Önemli Kişi, Kurum, Ürün veya Yerler\n"
        "3. Genel Ton / Duygu Eğilimi ve Gerekçesi"
    ),
    "Soru-Cevap ve Kritik Çıkarımlar": (
        "Aşağıdaki web metninden yola çıkarak Türkçe olarak şu başlıklarla yanıtla:\n"
        "1. Metnin Cevapladığı Temel Sorular\n"
        "2. Dikkat Çeken İddia veya Bulgular\n"
        "3. Eksik veya Net Olmayan Noktalar"
    ),
}


def analyze_scraped_text(
    text: str,
    api_key: str,
    analysis_type: str = "Genel Özet ve Ana Noktalar",
    custom_instruction: str = "",
    model_name: str = DEFAULT_MODEL,
) -> tuple[bool, str]:
    """Toplanan metni Gemini API ile analiz eder."""
    if not api_key or not api_key.strip():
        return False, "Gemini API anahtarı bulunamadı. Secrets veya giriş alanını kontrol edin."

    if not text or not text.strip():
        return False, "Analiz edilecek metin boş."

    trimmed_text = text[:MAX_INPUT_CHARS]
    was_truncated = len(text) > MAX_INPUT_CHARS

    base_instruction = ANALYSIS_PROMPTS.get(
        analysis_type, ANALYSIS_PROMPTS["Genel Özet ve Ana Noktalar"]
    )
    extra_part = (
        f"\nEk Kullanıcı İsteği: {custom_instruction.strip()}"
        if custom_instruction and custom_instruction.strip()
        else ""
    )
    truncation_note = (
        f"\nNot: Metin {MAX_INPUT_CHARS} karakter sınırına göre kırpılmıştır."
        if was_truncated
        else ""
    )

    prompt = (
        f"{base_instruction}{extra_part}{truncation_note}\n\n"
        f"--- WEB METNİ BAŞLANGICI ---\n{trimmed_text}\n--- WEB METNİ SONU ---"
    )

    try:
        client = genai.Client(api_key=api_key.strip())
        response = client.models.generate_content(
            model=model_name,
            contents=prompt,
            config=types.GenerateContentConfig(temperature=0.3),
        )
        result_text = (response.text or "").strip()
        if not result_text:
            return False, "Modelden boş yanıt döndü."
        return True, result_text
    except Exception as exc:
        return False, f"LLM analiz hatası: {exc}"
