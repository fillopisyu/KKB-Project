import logging
import os
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from dotenv import load_dotenv

# .env dosyasını yükle
load_dotenv()

# --- KLOUDEKS AYARLARI ---
# Sizin .env dosyanızdaki isimleri kullanıyoruz:
KLOUDEKS_BASE_URL = os.getenv("MIA_BASE_URL")
API_KEY = os.getenv("MIA_API_KEY")

# Hata Kontrolü
if not API_KEY:
    raise ValueError("❌ HATA: .env dosyasında 'MIA_API_KEY' bulunamadı! Lütfen dosya isimlendirmelerini kontrol edin.")

if not KLOUDEKS_BASE_URL:
    # Eğer .env'de yoksa varsayılanı kullan
    KLOUDEKS_BASE_URL = "https://mia.csp.kloudeks.com/v1"

# --- 1. EMBEDDING MODELİ (Hafıza) ---
# Model: qwen3-embedding-8b (Boyut: 4096)
embedding_model = OpenAIEmbeddings(
    model=os.getenv("EMBEDDING_MODEL", "qwen3-embedding-8b"),
    openai_api_key=API_KEY,
    openai_api_base=KLOUDEKS_BASE_URL,
    check_embedding_ctx_length=False,
    request_timeout=10,
    max_retries=3
)

class RetryEmptyChat(ChatOpenAI):
    """
    Model arada bir boş cevap dönüyor; boş cevap "bilgi yok" sanılmasın diye istek tekrarlanır.
    Aynı istek aynı sunucuda yine boş dönebildiği için tekrarlar sunucu tercihi olmadan ve daha yüksek sıcaklıkla yapılır.
    """

    def _generate(self, *args, **kwargs):
        result = super()._generate(*args, **kwargs)
        for attempt in range(1, 4):
            message = result.generations[0].message
            if message.content or message.tool_calls:
                break
            logging.getLogger("finsage").warning(
                f"Model boş cevap döndü ({message.response_metadata.get('finish_reason')}), tekrar {attempt}")
            result = super()._generate(*args, **{**kwargs, "temperature": 0.3 * attempt, "extra_body": None})
        return result


# OpenRouter'da önce denenecek sunucular (virgülle ayrılır); doluysa diğerlerine geçilir
LLM_PROVIDERS = [p.strip() for p in os.getenv("LLM_PROVIDERS", "").split(",") if p.strip()]

# --- 2. LLM MODELİ (Beyin) ---
# Model: gpt-oss-120b
llm_reasoning = RetryEmptyChat(
    model=os.getenv("LLM_MODEL", "gpt-oss-120b"),
    openai_api_key=API_KEY,
    openai_api_base=KLOUDEKS_BASE_URL,
    temperature=0,      # Denetçi olduğu için tutarlı olmalı
    max_tokens=12000,   # Düşünme adımları da bu sınırdan yer
    reasoning_effort=os.getenv("LLM_REASONING", "high"),
    extra_body={"provider": {"order": LLM_PROVIDERS}} if LLM_PROVIDERS else None,
    timeout=30,         # Takılan istek tüm formu bekletmesin
    max_retries=3
)

# --- SABİTLER ---
VECTOR_DB_PATH = os.path.join(os.getcwd(), "data", "chroma_db")


# --- UYGULAMA AYARLARI ---
class AppConfig:
    """Centralized application configuration"""
    
    # Agent settings
    MAX_PARALLEL_WORKERS = int(os.getenv("MAX_PARALLEL_WORKERS", "5"))
    AGENT_TIMEOUT_SECONDS = 60
    
    # Web scraper defaults
    DEFAULT_CRAWL_DEPTH = 2
    DEFAULT_CRAWL_LIMIT = 10
    DEFAULT_USE_CRAWL = True
    
    # Retrieval settings
    DOC_RETRIEVAL_K = 5
    MIN_DOC_RESPONSE_LENGTH = 50
    MIN_DATA_RESPONSE_LENGTH = 20
    
    # Content limits
    WEB_CONTENT_MAX_CHARS = 40000
    SNIPPET_MAX_CHARS = 1000
    
    # Confidence thresholds
    HIGH_CONFIDENCE_THRESHOLD = 70
    MEDIUM_CONFIDENCE_THRESHOLD = 40
    LOW_CONFIDENCE_THRESHOLD = 0