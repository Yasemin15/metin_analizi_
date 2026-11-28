import streamlit as st
from analyzer import ANALYSIS_PROMPTS, DEFAULT_MODEL, analyze_scraped_text
from scraper import scrape_with_bs4, scrape_with_selenium

st.set_page_config(
    page_title="Web Scraping & LLM Analiz Aracı",
    page_icon="🕸️",
    layout="wide",
)


def _get_api_key() -> str:
    """Önce Streamlit Secrets'tan API anahtarını okur, yoksa boş döner."""
    try:
        return st.secrets.get("GEMINI_API_KEY", "")
    except Exception:
        return ""


st.title("Web Scraping ve Büyük Dil Modeli (LLM) Analiz Aracı")
st.caption(
    "Farklı web scraping yöntemleriyle (BeautifulSoup ve Selenium) veri toplayın "
    "ve elde edilen metni LLM ile analiz edin."
)

with st.sidebar:
    st.header("Ayarlar")
    method = st.radio(
        "Scraping Yöntemi",
        options=["BeautifulSoup (Statik HTML)", "Selenium (Dinamik / JS)"],
        help="Statik sayfalarda BeautifulSoup daha hızlıdır; JS ile yüklenen sayfalarda Selenium tercih edilir.",
    )
    analysis_type = st.selectbox(
        "Analiz Türü",
        options=list(ANALYSIS_PROMPTS.keys()),
    )
    model_name = st.text_input("Gemini Model Adı", value=DEFAULT_MODEL)

    secret_key = _get_api_key()
    api_key = secret_key
    if not secret_key:
        api_key = st.text_input(
            "GEMINI_API_KEY",
            type="password",
            help="Streamlit Secrets tanımlı değilse buradan geçici girebilirsiniz.",
        )

url = st.text_input(
    "Hedef URL",
    placeholder="https://ornek-site.com/makale",
)
custom_instruction = st.text_input(
    "Ek Analiz Yönergesi (Opsiyonel)",
    placeholder="Örn: Teknik terimleri öne çıkar veya madde sayısını 5 ile sınırla.",
)

run_button = st.button("Veriyi Çek ve Analiz Et", type="primary")

if run_button:
    if not url.strip():
        st.warning("Lütfen geçerli bir URL girin.")
        st.stop()

    with st.spinner("1/2 - Web sayfasından veri toplanıyor..."):
        if method.startswith("BeautifulSoup"):
            ok_scrape, scraped_content = scrape_with_bs4(url.strip())
        else:
            ok_scrape, scraped_content = scrape_with_selenium(url.strip())

    if not ok_scrape:
        st.error(scraped_content)
        st.stop()

    st.success(f"Veri toplama başarılı ({len(scraped_content)} karakter temiz metin).")

    with st.spinner("2/2 - Büyük dil modeli ile metin analiz ediliyor..."):
        ok_analysis, analysis_result = analyze_scraped_text(
            text=scraped_content,
            api_key=api_key,
            analysis_type=analysis_type,
            custom_instruction=custom_instruction,
            model_name=model_name.strip() or DEFAULT_MODEL,
        )

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Çekilen ve Temizlenen Metin")
        st.text_area(
            label="Ham/Temiz Metin",
            value=scraped_content,
            height=420,
        )

    with col2:
        st.subheader("LLM Analiz Çıktısı")
        if ok_analysis:
            st.markdown(analysis_result)
        else:
            st.error(analysis_result)
