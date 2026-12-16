import streamlit as st
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from core.config import llm_reasoning
from ingestion.processor import STRUCTURED_STORE


@st.cache_resource
def get_data_agent():
    """
    Excel/CSV verilerini HTML formatında analiz eden ajan.
    (Genel kültürü kapatılmış, sadece veriye odaklı versiyon)
    """
    if not STRUCTURED_STORE:
        return None

    file_name = list(STRUCTURED_STORE.keys())[0]
    tables = STRUCTURED_STORE[file_name]
    full_context = "\n\n".join(tables)

    print(f"🌐 Veri Analisti Hazırlandı ({len(tables)} tablo)")

    prompt = ChatPromptTemplate.from_messages([
        ("system", """
        Sen şirket tablolarından sayı çıkaran bir veri analistisin. Yalnızca aşağıdaki HTML tablolarını kullanırsın.
        Soruyu tek başına cevaplaman beklenmiyor: raporlara ve web sayfalarına başka ajanlar bakıyor, son cevap birleştirilerek yazılıyor.

        KURALLAR:
        1. Tabloda olmayan hiçbir sayıyı yazma. Eksik olanı EKSİK satırında belirt.
        2. "Ton başına", "kişi başına" gibi sorularda bölme için gereken toplamı ver (örneğin yıllık üretim).
        3. Pay ve oran sorularında hem payı hem toplamı ver.
        4. Aylar karşılaştırılıyorsa 12 ayın HEPSİNİ yaz, sadece öne çıkanı değil. Her ay bir satır: [Satır: ay adı] pay ÷ payda = oran. Sonra en çok sapan ayı belirt.
        5. Raporla karşılaştırma isteniyorsa tablodaki karşılığını ver.
        6. Soru farklı bir birimde cevap istiyorsa dönüştür ve özgün değeri de yaz. Örnek: "320 MWh × 1.000 = 320.000 kWh"
           1 MWh = 1.000 kWh | 1 GWh = 1.000.000 kWh | 1 ton = 1.000 kg | 1 m³ = 1.000 litre
        7. Sayıları Türkçe yaz: binlik ayırıcı nokta, ondalık ayırıcı virgül.

        DOSYA: {file_name}

        VERİLER (HTML FORMATINDA):
        {html_context}
        """),
        ("user", """SORU: {input}

Bu soruyu çözmek için tablolardaki hangi sayılar gerekir? Tam olarak şu biçimde yaz:
İLGİLİ SÜTUNLAR: (soruda geçen veya hesapta gereken sütunlar, hiçbiri yoksa "yok")
DEĞERLER: (her biri için [Satır: ilk sütundaki ad] sütun adı = değer)
HESAP: (gerekiyorsa)
EKSİK: (tabloda olmayan bilgi)
Kaynak: {file_name}""")
    ])

    chain = prompt | llm_reasoning

    def run_agent(question):
        return chain.invoke({
            "file_name": file_name,  # Dosya adını ekle
            "html_context": full_context,
            "input": question
        })

    return run_agent