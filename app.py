import streamlit as st
import base64
import html
import os
import re
import time
import json
import logging
import concurrent.futures
from datetime import datetime
from typing import Dict, List
from langchain_core.exceptions import OutputParserException
from langchain_core.messages import HumanMessage
from streamlit.runtime.scriptrunner import get_script_run_ctx

# Configure logging FIRST
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%H:%M:%S'
)
logger = logging.getLogger(__name__)

# Now import other modules
from agents.data_agent import get_data_agent
from agents.doc_agent import get_doc_agent
from agents.web_scraper_trafilatura import get_web_scraper_agent
from agents.evaluator import evaluate_answer
from ingestion.processor import STRUCTURED_STORE, ingest_files
from core.config import llm_reasoning, AppConfig
from core.logger import logger
from core.answer_check import find_problems
from core.calculation import apply_calculation
from core.source_check import check_sources, known_files
from core.unit_converter import validate_and_convert_answer
from utils.validators import should_use_web_scraper, validate_ai_response, validate_question_structure
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser, JsonOutputParser
from dotenv import load_dotenv

# Fix for ThreadPoolExecutor context warnings
try:
    from streamlit.runtime.scriptrunner import add_script_run_ctx, get_script_run_ctx
except ImportError:
    # Fallback for older Streamlit versions
    add_script_run_ctx = None
    get_script_run_ctx = None

load_dotenv()

# Suppress harmless ScriptRunContext warnings from ThreadPoolExecutor
import logging
logging.getLogger("streamlit.runtime.scriptrunner.script_runner").setLevel(logging.ERROR)

# --- SAYFA ---
st.set_page_config(page_title="FinSage", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
    .block-container { max-width: 1240px; padding: 3rem 2.5rem 4rem; }
    h1 { font-size: 1.7rem !important; font-weight: 600 !important; padding-bottom: 0 !important; }
    [data-testid="stForm"] { border: 0; padding: 0; }

    .marka { font-size: 1.25rem; font-weight: 600; margin: 0; }
    .soluk { color: #5C6963; font-size: 0.9rem; margin: 0 0 1rem; }
    .alt-baslik { font-weight: 600; margin: 1.2rem 0 0.4rem; }
    .satir { font-size: 0.88rem; margin: 0 0 0.35rem; overflow-wrap: anywhere; }
    .satir span { color: #5C6963; }

    .soru { font-weight: 600; margin: 0 0 0.3rem; }
    .kaynak { font-size: 0.88rem; line-height: 1.5; }
    .kaynak .dosya { font-weight: 600; overflow-wrap: anywhere; margin: 0 0 0.3rem; }
    .kaynak .hesap { font-weight: 600; font-variant-numeric: tabular-nums; margin: 0 0 0.3rem; }
    .kaynak .neden { margin: 0 0 0.4rem; }
    .kaynak .guven { color: #5C6963; margin: 0; }
    .kaynak .kontrol { color: #9A5B00; font-weight: 600; margin: 0 0 0.4rem; }
    .kaynak .kesit { width: 100%; border: 1px solid #D5DBD8; border-radius: 3px; margin: 0 0 0.6rem; display: block; background: #fff; }
    .kaynak table.kesit { display: table; border-collapse: collapse; font-size: 0.78rem; font-variant-numeric: tabular-nums; }
    .kaynak table.kesit th, .kaynak table.kesit td { border: 0; border-bottom: 1px solid #E6EAE8; padding: 0.3rem 0.5rem; text-align: right; }
    .kaynak table.kesit th { color: #5C6963; font-weight: 400; vertical-align: bottom; line-height: 1.25; }
    .kaynak table.kesit th:first-child, .kaynak table.kesit td:first-child { text-align: left; }
    .kaynak tr.secili td { background: #FFE878; font-weight: 600; }
    .kaynak .metin { padding: 0.5rem 0.7rem; }
    .kaynak mark { background: #FFE878; color: inherit; padding: 0; }
    hr.ayrac { border: 0; border-top: 1px solid #D5DBD8; margin: 0.6rem 0 1rem; }

    /* Streamlit'in yükleme kutusundaki İngilizce metinler */
    [data-testid="stFileUploaderDropzoneInstructions"] { display: none; }
    [data-testid="stFileUploaderDropzone"] button p { font-size: 0; }
    [data-testid="stFileUploaderDropzone"] button p::after { content: "Dosya seç"; font-size: 0.9rem; }
    [data-testid="InputInstructions"], [data-testid="stSkillsNudge"] { display: none; }
</style>
""", unsafe_allow_html=True)

# --- LOGIC ---
def synthesize_strict_answer(question, data_result, doc_result, web_result=None):
    web_context = f"\nWEB CRAWLER SONUCU:\n{web_result}" if web_result else ""
    prompt = ChatPromptTemplate.from_template("""
    Sen profesyonel bir denetçisin. Soruya elindeki verilerle cevap ver.
    SORU: {question}
    VERİ: {data_output}
    DOKÜMAN: {doc_output}
    {web_context}
    Cevap:
    """)
    chain = prompt | llm_reasoning | StrOutputParser()
    return chain.invoke({"question": question, "data_output": data_result, "doc_output": doc_result, "web_context": web_context})

def solve_question_autofill_wrapper(ctx, question_obj, manual_urls, use_crawl, crawl_depth, crawl_limit):
    """
    Wrapper function that adds Streamlit context to worker threads.
    This prevents the 'missing ScriptRunContext' warning.
    """
    if ctx and add_script_run_ctx:
        add_script_run_ctx(ctx=ctx)
    
    return solve_question_autofill(question_obj, manual_urls, use_crawl, crawl_depth, crawl_limit)

def solve_question_autofill(question_obj, manual_urls=None, use_crawl=True, crawl_depth=2, crawl_limit=10):
    """Analyze a question and return suggested answer with timing information."""
    start_time = time.time()
    q_id = question_obj.get("questionId", "unknown")
    
    # Validate question structure
    if not validate_question_structure(question_obj):
        logger.error(f"Q{q_id}: Invalid question structure")
        return {
            "suggested_value": "",
            "selected_id": None,
            "selected_ids": [],
            "confidence_score": 0,
            "evidence_summary": "Geçersiz soru yapısı",
            "elapsed_time": 0
        }
    
    q_txt = question_obj.get("questionDescription", "")
    q_type = question_obj.get("questionType", "")
    q_opts = question_obj.get("answers", [])
    
    logger.info(f"Q{q_id}: Starting analysis - Type: {q_type}")
    
    # 1. Gather Context from Data Agent
    data_agent = get_data_agent()
    d_res = "Veri Yok"
    if data_agent:
        try:
            d_res = data_agent(q_txt).content
            logger.info(f"Q{q_id}: Data agent response length: {len(d_res)}")
        except Exception as e:
            logger.warning(f"Q{q_id}: Data agent error: {e}")
            d_res = "Veri Yok"
    
    # 2. Gather Context from Document Agent
    doc_agent = get_doc_agent()
    doc_res = "Doküman Yok"
    doc_raw = ""
    if doc_agent:
        try:
            result = doc_agent.invoke({"messages": [HumanMessage(content=q_txt)]})
            # Check if result is valid
            if result and "messages" in result and len(result["messages"]) > 0:
                doc_res = result["messages"][-1].content
                # Aramada gelen ham metin: son adım alıntıyı buradan birebir yapar
                passages = [p for m in result["messages"] if m.type == "tool" for p in str(m.content).split("\n\n---\n\n")]
                doc_raw = "\n\n".join(dict.fromkeys(passages))[:8000]
                # Validate content is not empty
                if not doc_res or doc_res.strip() == "":
                    logger.warning(f"Q{q_id}: Doc agent returned empty content")
                    doc_res = "Doküman Yok"
            else:
                logger.warning(f"Q{q_id}: Doc agent returned invalid structure")
                doc_res = "Doküman Yok"
            logger.info(f"Q{q_id}: Doc agent response length: {len(doc_res)}")
        except (json.JSONDecodeError, ValueError) as e:
            logger.debug(f"Q{q_id}: Doc agent returned empty response (expected for some questions)")
            doc_res = "Doküman Yok"
        except Exception as e:
            logger.warning(f"Q{q_id}: Doc agent error: {e}")
            doc_res = "Doküman Yok"

    # 3. Web Scraper (Smart Trigger)
    web_res = None
    
    # Debug: URL sayısını göster
    print(f"\n🔍 DEBUG Q{q_id}: manual_urls = {len(manual_urls) if manual_urls else 0}")
    print(f"🔍 DEBUG Q{q_id}: Checking web trigger...")
    
    if should_use_web_scraper(doc_res, d_res, question=q_txt):  # LLM karar verir
        print(f"✅ DEBUG Q{q_id}: Web trigger = TRUE!")
        
        if not manual_urls:
            logger.info(f"Q{q_id}: Web scraper suggested but no URLs available, skipping")
            print(f"⚠️ DEBUG Q{q_id}: BUT NO URLs!")
        else:
            try:
                print(f"🌐 DEBUG Q{q_id}: CALLING PLAYWRIGHT with {len(manual_urls)} URLs")
                logger.info(f"Q{q_id}: Triggering web scraper with {len(manual_urls)} URLs")
                scraper = get_web_scraper_agent()
                web_res = scraper(q_txt, manual_urls=manual_urls, use_crawl=use_crawl, 
                                max_depth=crawl_depth, limit=crawl_limit)
                print(f"✅ DEBUG Q{q_id}: Web result: {len(web_res) if web_res else 0} chars")
                logger.info(f"Q{q_id}: Web scraper response length: {len(web_res) if web_res else 0}")
            except Exception as e:
                logger.error(f"Q{q_id}: Web scraper error: {e}")
                web_res = None
    else:
        logger.debug(f"Q{q_id}: Web scraper not needed (sufficient info from doc/data)")

    # 4. AI Reasoning with Math Tool Support
    parser = JsonOutputParser()
    prompt = ChatPromptTemplate.from_template("""
    GÖREV: Aşağıdaki soruyu elindeki Rapor ve Web verilerine göre cevapla.
    
    SORU: {q_txt}
    TİP: {q_type}
    ŞIKLAR: {q_opts}
    
    ANALİZ VERİLERİ:
    - Excel/Data: {d_res}
    - Doküman: {doc_res}
    - Dokümandan ham bölümler: {doc_raw}
    - Web: {web_res}
    
    GEÇERLİ DOSYA ADLARI (başka ad yazma): {file_names}
    
    🚨 KRİTİK KAYNAK KURALI:
    - Excel/Data'da [Kaynak: dosya_adi.xlsx] varsa → Reference: "dosya_adi.xlsx"
    - Doküman'da [Kaynak: dosya_adi.pdf] varsa → Reference: "dosya_adi.pdf"  
    - Web'de [Kaynak: https://...] varsa → Reference: "https://..." (tam URL)
    ASLA kendi başına dosya adı veya URL uydurma!
    Eğer kaynak bilgisi yoksa, "Kaynak Belirtilmemiş" yaz.
    
    ÖNEMLİ KURALLAR:
    1. MATEMATİKSEL İŞLEMLER: Eğer hesaplama gerekiyorsa (toplama, çarpma, birim dönüşümü), 
       hesaplama adımlarını açıkça göster. Örnek: "24 MWh × 1.000 = 24.000 kWh"
    
    2. BİRİM DÖNÜŞÜMLERİ: Soru belirli bir birimde cevap istiyorsa (örn: kWh, kg, litre), 
       kaynaklarda farklı birimlerde veri varsa (MWh, ton, m³) mutlaka dönüştür ve hesaplamayı göster!
    
    2b. SAYI YAZIMI: Türkçe metinde nokta BİNLİK, virgül ONDALIK ayırıcıdır ("2.450 ton" = 2450 ton = 2.450.000 kg).
       Cevapta da binlik ayırıcı olarak nokta kullan, boşluk kullanma. Dönüşüm varsa proof alanında özgün değeri ve hesabı yaz.
    
    3. DİL: Tüm çıktılar TÜRKÇE olmalıdır. İngilizce kelime veya cümle kullanma.
    
    4. KANITLAMA: Her cevap için kaynak, kanıt ve referans belirt.
    
    5. KAYNAKLARI BİRLEŞTİR: Cevap birden fazla kaynaktan hesaplanıyorsa hepsini kullan. Kaynaklar çelişiyorsa bunu açıkça yaz ve farkı hesapla.
       Soru iki şey soruyorsa suggested_value ikisini de cevaplasın (örn: "Hayır, 300 m³ fark var").
    
    5b. HESABI SEN YAPMA, KOD YAPACAK: Cevap için toplama, çıkarma, çarpma veya bölme gerekiyorsa formülü evidence içindeki "calculation" alanına yaz
       ve sonucun geçeceği her yere (suggested_value ve proof) sonuç yerine [HESAP] yaz.
       - Formülde yalnızca sayı, + - * / ve parantez olsun. Binlik ayırıcı KULLANMA, ondalık için nokta kullan.
       - Ara sonucu yuvarlayıp yazma, asıl sayıları kullan.
       - Birimi formülde çevir. Örnek: 400 ton salım, 50 ton ürün, "ürün başına kaç kg" sorusu için formül "400 * 1000 / 50" olur.
       - Örnek: "50 - 120 / 400 * 100" formülü ile suggested_value "[HESAP] puan" olur.
       - Hesap gerekmiyorsa calculation boş olsun.
    
    5c. AJANLARIN HESAPLARI: Excel/Data bölümündeki aylık oranlar tablodan hesaplanmıştır, karşılaştırma sorularında onları kullan.
    
    6. BİLGİ YOKSA: Sorulan bilgi hiçbir kaynakta yoksa suggested_value "Belgelerde bulunamadı" olsun, confidence_score en fazla 20 olsun, sources boş liste olsun. Tahmin yapma.
    
    7. SOURCES LİSTESİ: Cevabın dayandığı her kaynak için bir kayıt ekle. Bu alıntılar belgede otomatik olarak aranacak, o yüzden BİREBİR olmalı.
       - Doküman: quote = "Dokümandan ham bölümler" içindeki tek bir cümlenin birebir kopyası, kendi cümlen değil
       - Web: quote = web metnindeki tek bir cümlenin birebir kopyası
       - Excel: quote = kullanılan satırın ilk sütunundaki ad (örn: "Ocak" veya "2025 YILI TOPLAM"), her satır için ayrı kayıt, en fazla 3 satır
    
    İSTENEN ÇIKTI (JSON):
    {{
      "suggested_value": "Bulduğun en doğru cevap (Metin, Sayı veya Seçenek)",
      "selected_id": "Eğer singleChoice ise eşleşen answerId (yoksa null)",
      "selected_ids": "Eğer multiChoice ise eşleşen answerId'lerin listesi (örn: [1, 3, 5])",
      "confidence_score": 0-100 arası sayı,
      "evidence": {{
        "answer": "Nihai cevap değeri. Örnek: '24.000 kWh' veya 'Evet, politika mevcut'",
        "proof": "DETAYLI TÜRKÇE AÇIKLAMA: Cevabın nasıl bulunduğunu, hesaplama varsa adım adım göster, hangi verilerin kullanıldığını açıkla. En fazla 3 kısa cümle. Örnek: 'Sürdürülebilirlik Raporu'nda 2023 yılı için 24 MWh enerji tüketimi belirtilmiştir. Sorunun istediği birim kWh olduğu için dönüşüm yapıldı: 24 MWh × 1.000 = 24.000 kWh. Bu değer şirketin toplam elektrik tüketimini göstermektedir.'",
        "reference": "SADECE VERİLEN DOSYA İSİMLERİNİ KULLAN! Yukarıdaki ANALİZ VERİLERİ bölümünde [Kaynak: dosya.pdf] formatında dosya isimleri var. Reference'ta bu isimleri AYNEN kullan, asla kendin uydurma. Eğer kaynak bilgisi yoksa 'Kaynak Belirtilmemiş' yaz. Format: 'Kaynak: [VERİLEN_DOSYA_ADI], Sayfa [X]'",
        "calculation": "Hesap gerekiyorsa formül, yoksa boş",
        "sources": [{{"file": "dosya adı veya tam URL", "quote": "birebir alıntı veya satır adı"}}]
      }}
    }}
    
    KANIT (evidence) YAPISI ÖRNEKLERİ:
    
    **REFERENCE FORMAT:**
    - PDF dosyası: "Sürdürülebilirlik_Raporu_2023.pdf, Sayfa 45"
    - Excel dosyası: "veri.xlsx, Tablo: Sheet1"
    - Web URL: "https://www.webtekno.com/makale"
    
    Örnek 1 - Matematiksel İşlem:
    {{
      "answer": "11.932.000 kg",
      "proof": "Kapsam 1 Emisyonlar tablosunda 2023 yılı için 11.932 tCO2e değeri bulunmaktadır. Sorunun istediği birim kg olduğu için dönüşüm yapıldı: 11.932 ton × 1.000 = 11.932.000 kg. Bu değer doğrudan operasyonel faaliyetlerden kaynaklanan sera gazı emisyonlarını temsil etmektedir.",
      "reference": "Kaynak: Sürdürülebilirlik_Raporu_2023.pdf, Sayfa 45, Kapsam 1 Emisyonlar Tablosu",
      "sources": [{{"file": "Sürdürülebilirlik_Raporu_2023.pdf", "quote": "2023 yılı Kapsam 1 emisyonu 11.932 tCO2e olmuştur."}}]
    }}
    
    Örnek 2 - Seçenekli Soru:
    {{
      "answer": "Evet",
      "proof": "Şirketin 2023 Sürdürülebilirlik Raporu'nun 'Çevre Politikaları' bölümünde detaylı bir çevre yönetim politikası açıklanmıştır. Politika, emisyon azaltma hedeflerini, enerji verimliliği önlemlerini ve atık yönetimi stratejilerini içermektedir.",
      "reference": "Kaynak: Akbank_Entegre_Rapor_2023.pdf, Sayfa 12-15, Çevre Politikaları Bölümü"
    }}
    
    ÖNEMLİ: 
    - "answer" alanı kısa ve net olmalı (sadece cevap)
    - "proof" alanı kısa açıklama ve hesaplamaları içermeli (en fazla 3 cümle)
    - "reference" alanı tam kaynak bilgisi vermeli (dosya, sayfa, tablo)
    - Tüm alanlar TÜRKÇE olmalı
    
    {feedback}
    """)
    
    try:
        inputs = {
            "q_txt": q_txt, "q_type": q_type, "q_opts": q_opts,
            "file_names": ", ".join(known_files() + list(manual_urls or [])),
            "d_res": d_res, "doc_res": doc_res, "doc_raw": doc_raw, "web_res": web_res, "feedback": ""
        }
        
        # Cevabı kod denetler: alıntı belgede var mı, hesap ve birim tutuyor mu? Sorun varsa en fazla iki kez düzelttirilir.
        for attempt in (1, 2, 3):
            try:
                # İlk cevap bozuk veya yarım geldiyse tekrarlar başka sunucuda denenir
                llm = llm_reasoning if attempt == 1 else llm_reasoning.bind(extra_body=None, temperature=0.2)
                result = validate_ai_response(question_obj, (prompt | llm | parser).invoke(inputs))
            except OutputParserException:
                if attempt == 3:
                    raise
                logger.warning(f"Q{q_id}: Deneme {attempt}, cevap JSON değil")
                inputs["feedback"] = "ÖNCEKİ CEVABIN GEÇERLİ JSON DEĞİLDİ. Sadece istenen JSON nesnesini yaz."
                continue
            result = apply_calculation(result)
            evidence = result.get("evidence")
            result["sources"] = check_sources(
                evidence.get("sources") or result.get("sources"), f'{result.get("suggested_value")} {evidence.get("proof")} {evidence.get("calculation")}'
            ) if isinstance(evidence, dict) else []
            problems = find_problems(q_txt, result)
            if not problems:
                break
            logger.info(f"Q{q_id}: Deneme {attempt}, kontrolde sorun: {problems}")
            inputs["feedback"] = "ÖNCEKİ CEVABINDA ŞU SORUNLAR VAR, DÜZELT:\n- " + "\n- ".join(problems)
        if problems:
            result["confidence_score"] = min(int(result.get("confidence_score") or 0), 50)
        
        # Apply unit conversion if needed
        if result.get("suggested_value"):
            result["suggested_value"] = validate_and_convert_answer(
                q_txt, 
                str(result["suggested_value"])
            )
        
        # Add elapsed time
        elapsed_time = time.time() - start_time
        result["elapsed_time"] = elapsed_time
        
        logger.info(f"Q{q_id}: Analysis complete - Confidence: {result.get('confidence_score')}%, Time: {elapsed_time:.2f}s")
        return result
        
    except Exception as e:
        elapsed_time = time.time() - start_time
        logger.error(f"Q{q_id}: Analysis failed: {e}")
        return {
            "suggested_value": "",
            "selected_id": None,
            "selected_ids": [],
            "confidence_score": 0,
            "evidence_summary": f"Analiz hatası: {str(e)}",
            "elapsed_time": elapsed_time
        }

# --- OTURUM ---
for key, default in {
    "target_urls": [], "processed_files": [], "form_questions": [], "form_meta": {},
    "form_data": {}, "fill_run": 0, "export_data": None,
}.items():
    if key not in st.session_state:
        st.session_state[key] = default


def esc(value) -> str:
    # Model bazen binlikleri dar boşlukla yazıyor: "25 600" -> "25.600"
    return html.escape(re.sub(r"(?<=\d)[\u202f\u00a0](?=\d{3}(?!\d))", ".", str(value or "")))


def saniye(value) -> str:
    return f"{value:.1f}".replace(".", ",") + " sn"


def fill_form(questions: List[Dict]) -> None:
    """Soruları paralel çözer, sonuçları session_state.form_data içine yazar."""
    results = {}
    total = len(questions)
    progress = st.progress(0.0, f"Sorular cevaplanıyor (0 / {total})")
    ctx = get_script_run_ctx() if get_script_run_ctx else None

    with concurrent.futures.ThreadPoolExecutor(max_workers=AppConfig.MAX_PARALLEL_WORKERS) as executor:
        futures = {
            executor.submit(solve_question_autofill_wrapper, ctx, q, st.session_state.target_urls, False, 1, 10): str(q["questionId"])
            for q in questions
        }
        for done, future in enumerate(concurrent.futures.as_completed(futures), start=1):
            qid = futures[future]
            try:
                res = future.result()
                results[qid] = {
                    "value": res.get("suggested_value") or "",
                    "selected_id": res.get("selected_id"),
                    "selected_ids": res.get("selected_ids") or [],
                    "confidence": int(res.get("confidence_score") or 0),
                    "evidence": res.get("evidence", res.get("evidence_summary", "")),
                    "sources": res.get("sources", []),
                    "elapsed_time": res.get("elapsed_time", 0),
                }
            except Exception as e:
                logger.error(f"Q{qid}: {e}")
                results[qid] = {"value": "", "selected_id": None, "selected_ids": [], "confidence": 0,
                                "evidence": f"Hata: {e}", "sources": [], "elapsed_time": 0}
            progress.progress(done / total, f"Sorular cevaplanıyor ({done} / {total})")

    st.session_state.form_data = results
    st.session_state.fill_run += 1
    st.session_state.export_data = None


def answer_widget(q: Dict, ai: Dict, key: str):
    """Soru tipine göre alanı çizer ve kullanıcının son cevabını döndürür."""
    options = q.get("answers", [])
    labels = [o["answerDescription"] for o in options]
    ids = [str(o["answerId"]) for o in options]

    if q["questionType"] == "singleChoice":
        index = ids.index(str(ai.get("selected_id"))) if str(ai.get("selected_id")) in ids else None
        return st.radio("Cevap", labels, index=index, key=key, label_visibility="collapsed")

    if q["questionType"] == "multiChoice":
        chosen = [labels[ids.index(str(i))] for i in ai.get("selected_ids", []) if str(i) in ids]
        return [label for i, label in enumerate(labels)
                if st.checkbox(label, value=label in chosen, key=f"{key}_{i}")]

    return st.text_area("Cevap", value=str(ai.get("value") or ""), key=key, height=80, label_visibility="collapsed")


def source_clip(src: Dict) -> None:
    """Kaynağın adını ve belgedeki yerini, kullanılan kısım sarı olacak şekilde gösterir."""
    page = f', sayfa {src["page"]}' if src.get("page") else ""
    parts = [f'<p class="dosya">{esc(src["file"])}{page}</p>']
    if src.get("image"):
        data = base64.b64encode(src["image"]).decode()
        parts.append(f'<img class="kesit" alt="{esc(src["quote"])}" src="data:image/png;base64,{data}">')
    for table in src.get("tables", []):
        head = "".join(f"<th>{esc(c)}</th>" for c in table["header"])
        body = "".join(f'<tr class="{"secili" if hit else ""}">' + "".join(f"<td>{esc(sayi(c))}</td>" for c in cells) + "</tr>"
                       for _, cells, hit in table["rows"])
        parts.append(f'<table class="kesit"><tr>{head}</tr>{body}</table>')
    if src.get("text"):
        before, hit, after = src["text"]
        parts.append(f'<p class="kesit metin">{esc(before)}<mark>{esc(hit)}</mark>{esc(after)}</p>')
    if not src["found"]:
        parts.append(f'<p class="kontrol">Bu alıntı belgede bulunamadı: {esc(src["quote"])}</p>')
    st.markdown(f'<div class="kaynak">{"".join(parts)}</div>', unsafe_allow_html=True)


def sayi(cell: str) -> str:
    """Tablodaki tam sayıları Türkçe binlik ayırıcıyla yazar."""
    return f"{int(cell):,}".replace(",", ".") if cell.isdigit() else cell


def merge_table_rows(sources: List[Dict]) -> List[Dict]:
    """Aynı dosyanın aynı tablosundan gelen satırları, tablodaki sırasıyla tek tabloda toplar."""
    merged, tables = [], {}
    for src in sources:
        if not src.get("tables"):
            merged.append(src)
            continue
        for table in src["tables"]:
            key = (src["file"], tuple(table["header"]))
            if key not in tables:
                tables[key] = {}
                merged.append({"file": src["file"], "quote": src["quote"], "found": True, "key": key})
            for order, cells, hit in table["rows"]:
                seen = tables[key].get(order, (cells, False))[1]
                tables[key][order] = (cells, hit or seen)
    for src in merged:
        if "key" in src:
            rows = [(order, *tables[src["key"]][order]) for order in sorted(tables[src["key"]])]
            src["tables"] = [{"header": list(src.pop("key")[1]), "rows": rows}]
    return merged


def needs_check(ai: Dict) -> bool:
    return ai["confidence"] < AppConfig.HIGH_CONFIDENCE_THRESHOLD or not ai["sources"] or not all(s["found"] for s in ai["sources"])


def evidence_block(ai: Dict) -> None:
    """Belgedeki kanıt, kısa gerekçe ve güven puanı."""
    evidence = ai.get("evidence", "")
    reason = evidence.get("proof", "") if isinstance(evidence, dict) else evidence
    formula = evidence.get("calculation") if isinstance(evidence, dict) else ""
    hesap = f'<p class="hesap">{esc(formula)}</p>' if formula else ""
    for src in merge_table_rows(ai["sources"]):
        source_clip(src)
    if not ai["sources"]:
        st.markdown('<div class="kaynak"><p class="kontrol">Kaynak yok, elle doldurun</p></div>', unsafe_allow_html=True)
    elif needs_check(ai):
        st.markdown('<div class="kaynak"><p class="kontrol">Otomatik kontrolden geçmedi, elle bakın</p></div>', unsafe_allow_html=True)
    st.markdown(
        f'<div class="kaynak">{hesap}<p class="neden">{esc(reason)}</p>'
        f'<p class="guven">Güven {ai["confidence"]}/100, {saniye(ai["elapsed_time"])}</p></div>',
        unsafe_allow_html=True)


# --- KENAR ÇUBUĞU: KAYNAKLAR ---
with st.sidebar:
    st.markdown('<p class="marka">FinSage</p><p class="soluk">Şirket belgelerinden form doldurur</p>', unsafe_allow_html=True)

    st.markdown('<p class="alt-baslik">Belgeler</p>', unsafe_allow_html=True)
    files = st.file_uploader("Belgeler", accept_multiple_files=True, label_visibility="collapsed")
    if files and st.button("Belgeleri oku", type="primary", width="stretch"):
        with st.spinner("Belgeler okunuyor"):
            folder = os.path.join(os.getcwd(), "data", "inputs")
            os.makedirs(folder, exist_ok=True)
            paths = []
            for f in files:
                path = os.path.join(folder, os.path.basename(f.name))
                with open(path, "wb") as out:
                    out.write(f.getbuffer())
                paths.append(path)
            ingest_files(paths)
            # Ajanlar önbellekte eski belgelerle kalmasın
            get_data_agent.clear()
            get_doc_agent.clear()
            st.session_state.processed_files = [os.path.basename(p) for p in paths]
    for name in st.session_state.processed_files:
        kind = "tablo olarak okundu" if name in STRUCTURED_STORE else "metin olarak okundu"
        st.markdown(f'<p class="satir">{esc(name)}<br><span>{kind}</span></p>', unsafe_allow_html=True)

    st.markdown('<p class="alt-baslik">Web sayfaları</p>', unsafe_allow_html=True)
    with st.form("url_form", clear_on_submit=True):
        url = st.text_input("Adres", placeholder="https://", label_visibility="collapsed")
        if st.form_submit_button("Adres ekle", width="stretch"):
            if url.startswith(("http://", "https://")) and url not in st.session_state.target_urls:
                st.session_state.target_urls.append(url)
            elif not url.startswith(("http://", "https://")):
                st.warning("Adres http:// veya https:// ile başlamalı.")
    for url in st.session_state.target_urls:
        st.markdown(f'<p class="satir">{esc(url)}<br><span>belgeler yetmezse bakılır</span></p>', unsafe_allow_html=True)

# --- ANA EKRAN: FORM ---
questions = st.session_state.form_questions
if not questions:
    st.title("Form seçin")
    st.markdown('<p class="soluk">Doldurulacak soruların bulunduğu JSON dosyasını yükleyin.</p>', unsafe_allow_html=True)
    uploaded = st.file_uploader("Soru dosyası", type="json", label_visibility="collapsed")
    if uploaded:
        meta = json.loads(uploaded.getvalue())
        st.session_state.form_meta = meta
        st.session_state.form_questions = meta.get("questions", [])
        st.session_state.form_data = {}
        st.rerun()
    st.stop()

meta = st.session_state.form_meta
filled = st.session_state.form_data
left, right = st.columns([3, 1], vertical_alignment="bottom")
with left:
    st.title(meta.get("formTitle") or "Soru formu")
    if filled:
        low = sum(1 for a in filled.values() if needs_check(a))
        note = f"{len(filled) - low} cevabın kaynağı belgede bulundu" + (f", {low} soruyu kontrol edin." if low else ".")
    else:
        note = f"{len(questions)} soru, henüz doldurulmadı."
    st.markdown(f'<p class="soluk">{note}</p>', unsafe_allow_html=True)
with right:
    start = st.button("Yeniden doldur" if filled else "Formu doldur", type="secondary" if filled else "primary", width="stretch")
if start:
    fill_form(questions)
    st.rerun()

with st.form(f"form_{st.session_state.fill_run}"):
    final_answers = {}
    for number, q in enumerate(questions, start=1):
        qid = str(q["questionId"])
        ai = filled.get(qid, {})
        st.markdown('<hr class="ayrac">', unsafe_allow_html=True)
        answer_col, source_col = st.columns([2, 3], gap="medium")
        with answer_col:
            st.markdown(f'<p class="soru">{number}. {esc(q["questionDescription"])}</p>', unsafe_allow_html=True)
            final_answers[qid] = answer_widget(q, ai, f"w_{st.session_state.fill_run}_{qid}")
        with source_col:
            if ai:
                evidence_block(ai)
    st.markdown('<hr class="ayrac">', unsafe_allow_html=True)
    if st.form_submit_button("Onayla ve kaydet", type="primary"):
        st.session_state.export_data = {
            "formId": meta.get("formId", "unknown"),
            "submittedAt": datetime.now().isoformat(),
            "totalQuestions": len(questions),
            "answers": [{
                "questionId": q["questionId"],
                "questionText": q["questionDescription"],
                "questionType": q["questionType"],
                "userAnswer": final_answers[str(q["questionId"])],
                "aiSuggestion": {k: v for k, v in filled.get(str(q["questionId"]), {}).items() if k != "sources"},
            } for q in questions],
        }

if st.session_state.export_data:
    st.download_button(
        "Cevapları indir (JSON)",
        data=json.dumps(st.session_state.export_data, ensure_ascii=False, indent=2),
        file_name=f"form_cevaplari_{datetime.now():%Y%m%d_%H%M}.json",
        mime="application/json")
