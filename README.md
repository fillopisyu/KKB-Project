# FinSage

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![LangChain](https://img.shields.io/badge/LangChain-1C3C3C?style=flat-square&logo=langchain&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)
![ChromaDB](https://img.shields.io/badge/ChromaDB-4B5563?style=flat-square)
![KKB Hackathon](https://img.shields.io/badge/KKB-Hackathon-0F766E?style=flat-square)

> **Yapay Zeka Destekli ESG Form Oto-Doldurma Sistemi** - Gelişmiş agentic mimari kullanarak çoklu kaynaktan akıllı veri çıkarımı ve form otomasyonu

Kredi Kayıt Bürosu (KKB) Hackathon'u için geliştirildi.

FinSage, sürdürülebilirlik ve ESG anketlerini otomatik olarak dolduran gelişmiş bir yapay zeka sistemidir. Excel/CSV verileri, PDF raporları ve web sayfaları gibi birden fazla kaynaktan bilgi çıkarır. Paralel işleme ve yüksek doğruluk için çoklu ajan mimarisi ile inşa edilmiştir.

![Doldurulmuş form: solda cevap, sağda belgede işaretlenmiş kaynağı ve hesabı](docs/ekran.jpg)

*Ekrandaki şirket ve belgeler kurgusaldır, `ornek-veri/` klasöründen gelir.*

### Yarışmadan sonra eklenenler (Aralık 2026)
- **Kaynak işaretleme**: Cevabın dayandığı cümle PDF'te, satır ise tabloda bulunur ve sarıyla gösterilir. Belgede bulunamayan alıntı ekranda belirtilir.
- **Hesabı kod yapar**: Model yalnızca formülü yazar, sonucu kod hesaplar ve cevaba yerleştirir.
- **Cevap denetimi**: Kaynak eksikse, sayı formülle tutmuyorsa veya birim çevrimi unutulmuşsa cevap düzeltilmek üzere modele geri gönderilir.
- **Yeni arayüz ve örnek veri**: Belgeleri karşılaştırmayı gerektiren 6 soruluk hazır bir örnek.

---

## Öne Çıkan Özellikler

### Çoklu Ajan Mimarisi
- **Veri Ajanı**: Yapılandırılmış verileri (Excel, CSV) akıllı birim dönüşümü ile analiz eder
- **Doküman Ajanı**: RAG (Retrieval Augmented Generation) kullanarak PDF'lerden bilgi çıkarır
- **Web Tarayıcı Ajanı**: ChromaDB tabanlı kalıcı önbellekleme ile web içeriği getirir ve analiz eder
- **Değerlendirici Ajan**: Kaynak kalitesi ve veri tamlığına dayalı güven skoru hesaplar


### Akıllı Özellikler
- **LLM Tabanlı Kaynak Tespiti**: Otomatik dosya tipi tespiti ve yönlendirme stratejisi
- **Otomatik Birim Dönüşümü**: Akıllı dönüşüm (MWh→kWh, ton→kg, m³→litre, GJ→kWh)
- **Çoklu Seçim Desteği**: Tek seçimli, çoklu seçimli ve açık metin sorularını işler
- **Kaynak Atıfları**: Her zaman dosya adları ve sayfa numaraları ile kaynakları gösterir
- **Cevap Doğrulama**: Alıntılar asıl belgede aranır, hesaplar kodla yapılır
- **Yedek Mekanizmalar**: Yerel veri yetersiz olduğunda web yedekli çok katmanlı arama

---

## Modüler Kod Yapısı

Proje, net sorumluluk ayrımı ile temiz, modüler bir mimari takip eder:

```
finsage/
├── app.py                          # Ana Streamlit uygulaması ve orkestrasyon
├── main.py                         # CLI giriş noktası (Streamlit alternatifi)
│
├── agents/                         # Uzmanlaşmış Yapay Zeka Ajanları
│   ├── __init__.py
│   ├── data_agent.py              # Excel/CSV yapılandırılmış veri analizcisi
│   ├── doc_agent.py               # PDF doküman RAG ajanı (LangChain)
│   ├── web_scraper_trafilatura.py # Uygulamanın kullandığı web modülü (ChromaDB önbellekli)
│   ├── web_scraper.py             # Firecrawl ile tarama (alternatif)
│   ├── web_scraper_bs4.py         # BeautifulSoup4 yedek tarayıcı
│   ├── web_scraper_playwright.py  # Playwright yedek tarayıcı
│   └── evaluator.py               # Cevap güven değerlendirme mantığı
│
├── core/                          # Çekirdek Konfigürasyon ve Yardımcılar
│   ├── __init__.py
│   ├── config.py                  # LLM, embedding modelleri ve uygulama ayarları
│   ├── logger.py                  # Merkezi loglama kurulumu
│   ├── source_check.py            # Alıntıyı belgede bulur ve işaretler
│   ├── calculation.py             # Modelin yazdığı formülü hesaplar
│   ├── answer_check.py            # Cevabı denetler, sorunları modele bildirir
│   └── unit_converter.py          # Birim dönüşüm mantığı ve doğrulama
│
├── ingestion/                     # Veri Alım Pipeline'ı
│   ├── __init__.py
│   └── processor.py               # LLM tabanlı dosya yönlendirme ve depolama
│
├── utils/                         # Yardımcı Fonksiyonlar
│   ├── __init__.py
│   ├── validators.py              # Girdi doğrulama ve temizleme
│   └── math_tool.py               # Ajanlar için matematiksel işlemler
│
├── data/                          # Veri Depolama
│   └── chroma_db/                 # ChromaDB vektör veritabanı (PDF + web önbellek)
│
├── logs/                          # Uygulama Logları
│   └── finsage_YYYYMMDD.log
│
├── tests/                         # Test Dosyaları
│   └── ...                        # Çeşitli test scriptleri ve çıktıları
│
├── ornek-veri/                    # Kurgusal şirket belgeleri, örnek sorular ve web sayfası
│
├── baslat.bat                     # Windows'ta uygulamayı ve örnek web sayfasını açar
├── requirements.txt               # Python bağımlılıkları
├── .env.example                   # Ortam değişkenleri şablonu
└── README.md                     # Bu dosya
```

### Modül Sorumlulukları

#### **`app.py`** - Ana Uygulama
- Streamlit UI başlatma ve düzen
- Dosya yükleme ve URL yönetimi
- Soru seti yükleme (JSON)
- Paralel soru işleme orkestrasyonu
- Cevap sentezi ve gösterimi
- Form gönderimi ve dışa aktarma

#### **`agents/`** - Uzmanlaşmış AI Ajanları
Her ajan belirli bir veri kaynağı için tasarlanmıştır:

- **`data_agent.py`**: RAM'de HTML tabloları olarak saklanan yapılandırılmış verileri okur
- **`doc_agent.py`**: ChromaDB vektör deposu kullanarak RAG tabanlı PDF doküman araması
- **`web_scraper_trafilatura.py`**: Verilen sayfaları okur, ChromaDB'de saklar ve soruyla ilgili bölümü bulur
- **`evaluator.py`**: Kaynak kalitesine dayalı kural tabanlı güven skorlaması (0-100)

#### **`ingestion/processor.py`** - Akıllı Dosya Yönlendirici
- **LLM tabanlı karar verme**: Optimal işleme stratejisini belirlemek için dosya parçalarını analiz eder
- Dosyaları şuraya yönlendirir: `STRUCTURED` (RAM), `VECTOR` (ChromaDB), veya `URL_LIST` (web linkleri)
- Aynı isimli dosya yeniden yüklenirse eski parçaları yenisiyle değiştirir
- PDF, DOCX, Excel, CSV ve metin dosyalarını işler

#### **`core/`** - Konfigürasyon Katmanı
- **`config.py`**: Merkezi LLM ayarları (KLOUDEKS/OpenAI), embedding modelleri, yollar
- **`logger.py`**: Dosya rotasyonu ile yapılandırılmış loglama
- **`unit_converter.py`**: Enerji, emisyon, hacim ve kütle birim dönüşümleri

---

## Genel Sistem Mimarisi

### Üst Seviye Sistem Tasarımı

```mermaid
graph TB
    subgraph "Kullanici Arayuzu"
        UI[Streamlit UI]
        UPLOAD[Dosya Yukleme]
        URLS[Manuel URLler]
        JSON[Soru Seti JSON]
    end
    
    subgraph "Alim Katmani"
        ROUTER[LLM Tabanli Router - processor.py]
        ROUTER -->|STRUCTURED| RAM[(RAM Depo - HTML Tablolar)]
        ROUTER -->|VECTOR| VECT[(ChromaDB - Vektor Depo)]
        ROUTER -->|URL_LIST| URLS_STORE[(URL Depo - Liste)]
    end
    
    subgraph "Ajan Katmani"
        DATA[Veri Ajani - Excel/CSV]
        DOC[Dokuman Ajani - PDF RAG]
        WEB[Web Tarayici - ChromaDB Onbellek]
    end
    
    subgraph "Isleme Katmani"
        SYNTH[Cevap Sentezleyici - Coklu Kaynak Birlestirme]
        CONV[Birim Donusturucu - MWh to kWh vb.]
        EVAL[Guven Degerlendirici - Kural Tabanli Skorlama]
    end
    
    subgraph "Depolama"
        RAM
        VECT
        URLS_STORE
        CACHE[(ChromaDB Web Onbellek - URL to Embeddings)]
    end
    
    UI --> UPLOAD
    UI --> URLS
    UI --> JSON
    
    UPLOAD --> ROUTER
    URLS --> URLS_STORE
    JSON --> PARALLEL[Paralel Yurutucu - ThreadPoolExecutor]
    
    PARALLEL --> DATA
    PARALLEL --> DOC
    PARALLEL --> WEB
    
    DATA --> RAM
    DOC --> VECT
    WEB --> URLS_STORE
    WEB --> CACHE
    
    DATA --> SYNTH
    DOC --> SYNTH
    WEB --> SYNTH
    
    SYNTH --> CONV
    CONV --> EVAL
    EVAL --> RESULT[Nihai Cevap - Guven - Kanit]
    
    RESULT --> UI
    
    style UI fill:#1e293b,stroke:#FF5100,stroke-width:3px
    style ROUTER fill:#334155,stroke:#FF5100,stroke-width:2px
    style SYNTH fill:#334155,stroke:#FF5100,stroke-width:2px
    style RESULT fill:#059669,stroke:#10b981,stroke-width:2px
```

---

## Agentic Mimari: Karar Verme ve Görev İşleme

### Çoklu Ajan Koordinasyon Akışı

Sistem, her ajanın belirli bir veri kaynağında uzmanlaştığı **hiyerarşik çoklu ajan mimarisi** kullanır. Orkestratör (`solve_question_autofill` fonksiyonu) tüm ajanları koordine eder ve yanıtlarını sentezler.

```mermaid
sequenceDiagram
    participant Kullanici
    participant Orkestrator
    participant VeriAjani
    participant DokümanAjani
    participant WebAjani
    participant Sentezleyici
    participant Degerlendirici
    
    Kullanici->>Orkestrator: Soru Gonder
    
    par Paralel Yurutme
        Orkestrator->>VeriAjani: Excel/CSV Sorgula
        VeriAjani-->>VeriAjani: HTML Tablolarda Ara
        VeriAjani-->>Orkestrator: Sonuc Kaynak
    and
        Orkestrator->>DokümanAjani: PDFleri Sorgula
        DokümanAjani-->>DokümanAjani: RAG Benzerlik Aramasi
        DokümanAjani-->>DokümanAjani: Sayfa Numaralari Cikar
        DokümanAjani-->>Orkestrator: Sonuc Kaynak Sayfa
    and
        Orkestrator->>WebAjani: Web Sorgula
        WebAjani-->>WebAjani: Onbellegi Kontrol Et
        alt Onbellek Var
            WebAjani-->>WebAjani: Onbellekteki Embeddinglari Kullan
        else Onbellek Yok
            WebAjani-->>WebAjani: Tara Parca Embed Onbellek
        end
        WebAjani-->>Orkestrator: Sonuc URL
    end
    
    Orkestrator->>Sentezleyici: Tum Sonuclari Birlestir
    Sentezleyici-->>Sentezleyici: Catisma Cozumu
    Sentezleyici-->>Sentezleyici: Birim Donusum Kontrolu
    Sentezleyici->>Degerlendirici: Guven Hesapla
    Degerlendirici-->>Degerlendirici: Kural Tabanli Skorlama
    Degerlendirici-->>Orkestrator: Nihai Cevap Paketi
    
    Orkestrator->>Kullanici: Cevap Kanit Guven
```

### Ajan Karar Verme Süreci

#### 1. **Alım Yönlendirici Kararı (LLM Tabanlı)**

Bir dosya yüklendiğinde, `processor.py` modülü bir parçayı analiz etmek ve işleme stratejisine karar vermek için LLM kullanır:

```mermaid
flowchart TD
    START[Dosya Yuklendi] --> SNIPPET[Dosya Parcasi Cikar - Ilk 1000 karakter]
    SNIPPET --> LLM{LLM Analizci - Ne Tur Veri?}
    
    LLM -->|Yapilandirilmis veri - tablolar sayilar| STRUCTURED[Strateji: STRUCTURED]
    LLM -->|Yapilandirilmamis metin - paragraflar raporlar| VECTOR[Strateji: VECTOR]
    LLM -->|URL listesi| URLS[Strateji: URL_LIST]
    
    STRUCTURED --> RAM[(RAM'de Sakla - HTML Tablo)]
    VECTOR --> SPLIT[Metni Parca - RecursiveCharacterTextSplitter]
    URLS --> URL_STORE[(URLleri Sakla - Liste)]
    
    SPLIT --> EMBED[Embedding Uret - qwen3-embedding-8b]
    EMBED --> CHROMA[(ChromaDB'de Sakla - Vektor Veritabani)]
    
    RAM --> READY[Veri Ajani icin Hazir]
    CHROMA --> READY2[Dokuman Ajani icin Hazir]
    URL_STORE --> READY3[Web Ajani icin Hazir]
    
    style LLM fill:#FF5100,stroke:#fff,stroke-width:2px,color:#fff
    style RAM fill:#059669,stroke:#fff,stroke-width:2px
    style CHROMA fill:#0891b2,stroke:#fff,stroke-width:2px
    style URL_STORE fill:#7c3aed,stroke:#fff,stroke-width:2px
```

**LLM Prompt (Basitleştirilmiş):**
```
Dosya türü sınıflandırıcısısın. Bu dosya parçasını analiz et ve belirle:
- STRUCTURED: Tablolar, CSV verisi veya yapılandırılmış sayısal veri içeriyorsa
- VECTOR: Yapılandırılmamış metin (raporlar, dokümanlar, paragraflar) içeriyorsa
- URL_LIST: Web URL listesi içeriyorsa

Dosya: {file_name}
Parça: {snippet}

Çıktı: SADECE bir kelime: STRUCTURED, VECTOR, veya URL_LIST
```

#### 2. **Soru İşleme Karar Ağacı**

Her soru için, orkestratör veri kullanılabilirliğine göre hangi ajanları çağıracağına karar verir:

```mermaid
flowchart TD
    Q[Kullanici Sorusu] --> CHECK{Mevcut Kaynaklari Kontrol Et}
    
    CHECK -->|Excel/CSV var| DATA_CALL[Veri Ajani Cagir]
    CHECK -->|PDF var| DOC_CALL[Dokuman Ajani Cagir]
    CHECK -->|URL var| WEB_CALL[Web Ajani Cagir]
    
    DATA_CALL --> DATA_RESULT[Veri Sonucu - Dosya Adi]
    DOC_CALL --> DOC_RESULT[Dokuman Sonucu - Sayfa No]
    WEB_CALL --> CACHE_CHECK{Web Onbellegi Kontrol}
    
    CACHE_CHECK -->|Var| FAST_SEARCH[Onbellekteki Embeddinglari Kullan - 10x Hizli]
    CACHE_CHECK -->|Yok| SCRAPE[Tara Parca Embed Onbellege Kaydet]
    
    FAST_SEARCH --> WEB_RESULT[Web Sonucu - URL]
    SCRAPE --> WEB_RESULT
    
    DATA_RESULT --> MERGE{Cevaplari Sentezle}
    DOC_RESULT --> MERGE
    WEB_RESULT --> MERGE
    
    MERGE --> CONFLICT{Coklu Kaynak Catismasi?}
    
    CONFLICT -->|Evet| PRIORITY[Oncelik Sirasi: 1.Dokuman 2.Veri 3.Web]
    CONFLICT -->|Hayir| COMBINE[Kanitlari Birlestir]
    
    PRIORITY --> UNIT{Birim Donusumu Gerekli?}
    COMBINE --> UNIT
    
    UNIT -->|Evet| CONVERT[Birimleri Donustur - MWh to kWh vb]
    UNIT -->|Hayir| CONFIDENCE[Guven Hesapla - Kaynak Kalitesine Gore]
    
    CONVERT --> CONFIDENCE
    CONFIDENCE --> FINAL[Nihai Cevap Paketi]
    
    style CACHE_CHECK fill:#FF5100,stroke:#fff,stroke-width:2px,color:#fff
    style MERGE fill:#0891b2,stroke:#fff,stroke-width:2px
    style CONFIDENCE fill:#059669,stroke:#fff,stroke-width:2px
```

#### 3. **Cevap Sentez Mantığı**

`solve_question_autofill` fonksiyonu ajanlardan gelen sonuçları birleştirir:

1. Cevap birden fazla kaynağa dayanıyorsa bilgiler birleştirilir. Kaynaklar çelişiyorsa fark cevapta belirtilir.
2. Model, kullandığı cümleleri ve tablo satırlarını birebir yazar. `core/source_check.py` bunları asıl belgede arar.
3. Hesap gerekiyorsa model formülü yazar, sonucu `core/calculation.py` bulur.
4. `core/answer_check.py` bir sorun bulursa cevap en fazla iki kez düzelttirilir. Sorun sürerse güven skoru düşürülür ve soru "elle bakın" notuyla gösterilir.
5. Bilgi hiçbir kaynakta yoksa cevap "Belgelerde bulunamadı" olur.

---

## Doküman Okuma Süreci ve RAG Pipeline

### Doküman Alım Pipeline'ı

```mermaid
flowchart LR
    subgraph "Yukleme Asamasi"
        PDF[PDF Dosyalari - DOCX Dosyalari]
    end
    
    subgraph "Parca Analizi"
        SNIPPET[Ilk 1000 Karakter Cikar]
        LLM[LLM Siniflandirici]
    end
    
    subgraph "Isleme"
        LOADER[PyPDFLoader - UnstructuredWordDocumentLoader]
        SPLITTER[Metin Bolme - Parca:1000 - Cakisma:100]
    end
    
    subgraph "Embedding"
        EMBED[Qwen3 Embedding - Boyut:4096]
    end
    
    subgraph "Depolama"
        CHROMA[(ChromaDB - Kalici Depo - Metadata ile)]
    end
    
    PDF --> SNIPPET
    SNIPPET --> LLM
    LLM -->|VECTOR| LOADER
    LOADER --> SPLITTER
    SPLITTER --> EMBED
    EMBED --> CHROMA
    
    style CHROMA fill:#0891b2,stroke:#fff,stroke-width:3px
    style LLM fill:#FF5100,stroke:#fff,stroke-width:2px,color:#fff
```

### RAG Sorgu Akışı (Doküman Ajanı)

Bir soru sorulduğunda, Doküman Ajanı şu adımları gerçekleştirir:

```mermaid
flowchart TD
    START[Kullanici Sorusu] --> EMBED_Q[Soruyu Embedle - qwen3-embedding-8b]
    
    EMBED_Q --> SEARCH[Vektor Benzerlik Aramasi - MMR Algoritmasi]
    
    SEARCH --> PARAMS{Arama Parametreleri}
    PARAMS --> P1[k=5: En iyi 5 parcayi dondur]
    PARAMS --> P2[fetch_k=50: 50 aday degerlendir]
    PARAMS --> P3[lambda_mult=0.5: Benzerlik ve cesitlilik dengesi]
    
    P1 & P2 & P3 --> RETRIEVE[Dokumanla Metadata Getir]
    
    RETRIEVE --> META{Metadata Cikar}
    META --> PAGE[Sayfa Numaralari - 0-indexed to 1-indexed]
    META --> SOURCE[Kaynak Dosya Adi]
    
    PAGE & SOURCE --> FORMAT[Kanit Formatla - Kaynak dosya.pdf Sayfa 34]
    
    FORMAT --> LLM[LLM Sentez - gpt-oss-120b]
    
    LLM --> PROMPT{Sistem Promptu}
    PROMPT --> RULE1[Asla bilgi uydurma]
    PROMPT --> RULE2[Her zaman kaynak ve sayfa belirt]
    PROMPT --> RULE3[Gerekirse birimleri donustur]
    PROMPT --> RULE4[Esleme yoksa bulunamadi don]
    
    RULE1 & RULE2 & RULE3 & RULE4 --> ANSWER[Yapilandirilmis Cevap Kanit Kaynak]
    
    style SEARCH fill:#0891b2,stroke:#fff,stroke-width:2px
    style LLM fill:#FF5100,stroke:#fff,stroke-width:2px,color:#fff
    style ANSWER fill:#059669,stroke:#fff,stroke-width:2px
```

**Temel RAG Konfigürasyonu:**
- **Embedding Modeli**: `qwen3-embedding-8b` (4096 boyut)
- **Arama Algoritması**: MMR (Maksimum Marjinal İlgililik) çeşitlilik için
- **Parça Boyutu**: 1000 karakter, 100 karakter çakışma ile
- **Getirme Sayısı**: 50 adaydan en ilgili 5 parça

**Metadata Koruma:**
```python
# PyPDFLoader otomatik olarak metadata ekler:
{
    "page": 33,  # 0-indexed sayfa numarası
    "source": "/path/to/report.pdf"
}

# Doküman Ajanı kullanıcı dostu formata çevirir:
"150 MWh enerji tüketimi (Kaynak: Surdurulebilirlik_Raporu.pdf, Sayfa 34)"
```

---

## Performans Optimizasyon Stratejisi

### Paralel İşleme Mimarisi

```mermaid
gantt
    title Soru Isleme Zaman Cetveli (5 Paralel Worker)
    dateFormat X
    axisFormat %s
    
    section Worker 1
    Soru 1 :0, 12
    Soru 6 :12, 20
    
    section Worker 2
    Soru 2 :0, 8
    Soru 7 :8, 15
    
    section Worker 3
    Soru 3 :0, 15
    Soru 8 :15, 22
    
    section Worker 4
    Soru 4 :0, 10
    Soru 9 :10, 18
    
    section Worker 5
    Soru 5 :0, 9
    Soru 10 :9, 14
```

**Konfigürasyon:**
```python
# core/config.py
class AppConfig:
    MAX_PARALLEL_WORKERS = 5      # Eşzamanlı thread sayısı
    AGENT_TIMEOUT_SECONDS = 60    # Soru başına timeout
```

**Beklenen Performans:**
- **Seri İşleme**: 25 soru × 9s ortalama = 225 saniye
- **Paralel İşleme**: 25 soru ÷ 5 worker = ~45 saniye
- **Hızlanma**: Paralelleştirme ile ~%400 daha hızlı

### Web Tarama Önbellek Stratejisi

```mermaid
flowchart TD
    URL[Web URL Sorgusu] --> HASH[URL Hash Uret - MD5 veya SHA256]
    
    HASH --> CHECK{ChromaDB Kontrol - Koleksiyon: web_content}
    
    CHECK -->|Onbellek Var| CACHED[Onbellekteki Embeddinglari Getir]
    CHECK -->|Onbellek Yok| SCRAPE[URL Tara - requests ve BeautifulSoup]
    
    CACHED --> SEARCH1[Benzerlik Aramasi - 100ms]
    SCRAPE --> CHUNK[Metni Parca - 1000 karakter]
    CHUNK --> EMBED[Embedding Uret - 2s]
    EMBED --> STORE[ChromaDB Kaydet - URL metadata ile]
    STORE --> SEARCH2[Benzerlik Aramasi - 100ms]
    
    SEARCH1 --> RESULT{Sonuc}
    SEARCH2 --> RESULT
    
    RESULT --> TIME1[Onbellek Var: 100ms]
    RESULT --> TIME2[Onbellek Yok: 10s]
    
    style CHECK fill:#FF5100,stroke:#fff,stroke-width:2px,color:#fff
    style CACHED fill:#059669,stroke:#fff,stroke-width:2px
    style SCRAPE fill:#dc2626,stroke:#fff,stroke-width:2px
```

**Önbellek Avantajları:**
- **İlk Sorgu**: ~10 saniye (tarama + parçalama + embedding + kaydetme)
- **Sonraki Sorgular**: ~100ms (doğrudan embedding araması)
- **Hızlanma**: Tekrarlanan URL'lerde ~100x daha hızlı
- **Depolama**: ChromaDB koleksiyonu `web_content` - `data/chroma_db/` içinde

---

## Hızlı Başlangıç

### Gereksinimler
- Python 3.11+
- OpenAI uyumlu bir API anahtarı (ör. [OpenRouter](https://openrouter.ai))

### Kurulum

1. **Depoyu klonlayın**
```bash
git clone https://github.com/fillopisyu/KKB-Project.git
cd KKB-Project
```

2. **Sanal ortamı kurun ve bağımlılıkları yükleyin**
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

3. **Ortamı yapılandırın**

`.env.example` dosyasını `.env` adıyla kopyalayıp `MIA_API_KEY` satırına anahtarınızı yazın.

4. **Uygulamayı çalıştırın**

Windows'ta `baslat.bat` uygulamayı ve örnek web sayfasını birlikte açar. Elle açmak için:
```bash
streamlit run app.py
```

Uygulama `http://localhost:8501` adresinde açılır.

### Örnek veriyle deneyin

1. `ornek-veri/` içindeki Excel ve PDF dosyasını yükleyip **Belgeleri oku**'ya basın.
2. Web sayfası olarak `http://127.0.0.1:8600/` adresini ekleyin. `baslat.bat` kullanmadıysanız sayfayı `python -m http.server 8600 --directory ornek-veri/web` ile açın.
3. `sorular.json` dosyasını seçip **Formu doldur**'a basın.

---

## Kullanım Kılavuzu

### 1. Veri Kaynaklarını Yükleyin

- **Belgeler**: PDF, Word, Excel ve CSV dosyalarını seçip **Belgeleri oku**'ya basın
  - PDF/DOCX → Vektör veritabanına (ChromaDB) işlenir
  - Excel/CSV → HTML tablolarına dönüştürülür ve RAM'de saklanır
- **Web sayfaları**: Adresi yazıp **Adres ekle**'ye basın. Belgelerdeki bilgi yetmezse bu sayfalara bakılır

### 2. Soru Setini Yükleyin

- Sorularınızı içeren bir JSON dosyası yükleyin
- Format örneği:
```json
{
  "formId": "123",
  "questions": [
    {
      "questionId": 1,
      "questionDescription": "2023 yılında toplam enerji tüketimi kaç kWh?",
      "questionType": "openText",
      "answers": []
    },
    {
      "questionId": 2,
      "questionDescription": "ISO 14001 sertifikasına sahip misiniz?",
      "questionType": "singleChoice",
      "answers": [
        {"answerId": 1, "answerDescription": "Evet"},
        {"answerId": 2, "answerDescription": "Hayır"}
      ]
    }
  ]
}
```

### 3. Cevapları Oluşturun

**Formu doldur** butonuna basın. Sorular paralel işlenir (5 worker) ve form, cevaplar ile kanıtları gösterilerek dolar.

### 4. İnceleyin ve Kaydedin

- Sağ tarafta cevabın kaynağını, işaretli bölümü, hesabı ve güven skorunu (0-100) inceleyin
- "Kaynak yok" veya "Otomatik kontrolden geçmedi" notu olan soruları elle kontrol edin
- Gerekirse cevapları değiştirin
- **Onayla ve kaydet**'e basıp sonucu JSON olarak indirin

---

## Konfigürasyon Seçenekleri

### `core/config.py`

```python
class AppConfig:
    # Performans Ayarları
    MAX_PARALLEL_WORKERS = 5           # Eşzamanlı soru işleme
    AGENT_TIMEOUT_SECONDS = 60         # Soru başına timeout
    
    # Getirme Ayarları
    DOC_RETRIEVAL_K = 5                # Getirilecek parça sayısı
    MIN_DOC_RESPONSE_LENGTH = 50       # Minimum geçerli doküman yanıtı
    MIN_DATA_RESPONSE_LENGTH = 20      # Minimum geçerli veri yanıtı
    
    # İçerik Limitleri
    WEB_CONTENT_MAX_CHARS = 40000      # İşlenecek maksimum web içeriği
    SNIPPET_MAX_CHARS = 1000           # LLM analizi için dosya parçası
    
    # Güven Eşikleri
    HIGH_CONFIDENCE_THRESHOLD = 70     # Yeşil gösterge
    MEDIUM_CONFIDENCE_THRESHOLD = 40   # Sarı gösterge
    LOW_CONFIDENCE_THRESHOLD = 0       # Kırmızı gösterge
```

### LLM Modelleri

Modeller `.env` dosyasından ayarlanır:

| Değişken | Açıklama |
|---|---|
| `MIA_API_KEY`, `MIA_BASE_URL` | OpenAI uyumlu API anahtarı ve adresi |
| `LLM_MODEL` | Muhakeme modeli (`gpt-oss-120b`) |
| `EMBEDDING_MODEL` | Embedding modeli (`qwen3-embedding-8b`, 4096 boyut) |
| `LLM_PROVIDERS` | OpenRouter'da önce denenecek sunucular, boş bırakılabilir |
| `LLM_REASONING` | Düşünme düzeyi: `low`, `medium`, `high` |

---

## Test

Kaynak, hesap ve cevap denetimi testleri (API anahtarı gerekmez):
```bash
python -m pytest tests/test_evidence.py -v
```

Uçtan uca testleri çalıştırın:
```bash
python -m pytest tests/test_end_to_end.py -v
```

Tek tek bileşenleri test edin:
```bash
python -m pytest tests/test_web_scraper.py -v
python -m pytest tests/test_cache.py -v
```

---

## Loglama

Loglar günlük rotasyon ile `logs/finsage_YYYYMMDD.log` dosyasına yazılır.

**Log Seviyeleri:**
- **INFO**: İşleme adımları, zamanlama, başarılı operasyonlar
- **WARNING**: Kritik olmayan sorunlar (ör. eksik metadata)
- **ERROR**: Dikkat gerektiren hatalar (ör. API hataları)

Gerçek zamanlı logları görüntüleyin:
```bash
# Linux/Mac
tail -f logs/finsage_$(date +%Y%m%d).log

# Windows PowerShell
Get-Content logs/finsage_$(Get-Date -Format "yyyyMMdd").log -Wait
```

---

## Sorun Giderme

### Yaygın Sorunlar

**1. ChromaDB İçe Aktarma Hatası**
```bash
pip install --upgrade chromadb
```

**2. API Anahtarı Hataları**
- `.env` dosyasının `MIA_API_KEY` içerdiğini doğrulayın
- API anahtarı geçerliliğini ve bakiyesini kontrol edin. Bakiye biterse (402 hatası) sorular "Belgelerde bulunamadı" dönebilir

**3. Büyük Dosyalarla Bellek Sorunları**
- `ingestion/processor.py` içinde parça boyutunu artırın
- `core/config.py` içinde `MAX_PARALLEL_WORKERS` değerini azaltın
- Aynı anda daha az PDF işleyin

**4. Timeout Hataları**
- `core/config.py` içinde `AGENT_TIMEOUT_SECONDS` değerini artırın
- Web tarama için internet bağlantısını kontrol edin

**5. Birim Dönüşüm Hataları**
- Desteklenen dönüşümler için `core/unit_converter.py` dosyasını inceleyin
- Belirli dönüşüm hataları için logları kontrol edin
- Girdi veri formatını doğrulayın

---

## Katkıda Bulunma

1. Depoyu fork edin
2. Bir özellik dalı oluşturun (`git checkout -b feature/harika-ozellik`)
3. Değişiklikleri commit edin (`git commit -m 'Harika özellik ekle'`)
4. Dala push edin (`git push origin feature/harika-ozellik`)
5. Bir Pull Request açın

**Kodlama Standartları:**
- Python kodu için PEP 8'i takip edin
- Tüm fonksiyonlara docstring ekleyin
- Mimari değişiklikler için README'yi güncelleyin
- Yeni özellikler için testler ekleyin

---

## Lisans

Bu proje özel ve gizlidir.

---

## Teşekkürler

- **LangChain**: Ajan framework'ü ve RAG implementasyonu
- **Streamlit**: Güzel reaktif UI framework'ü
- **ChromaDB**: Yüksek performanslı vektör veritabanı
- **Firecrawl**: Güvenilir web tarama API'si
- **KLOUDEKS**: LLM ve embedding altyapısı

---

## İletişim

Sorular veya destek için lütfen KKB Greendeks geliştirme ekibi ile iletişime geçin.

---

**ile KKB Greendeks için geliştirildi**

*Son Güncelleme: Aralık 2026*
