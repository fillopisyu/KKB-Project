"""
Cevabın dayandığı alıntıyı asıl belgede arar ve o bölümü gösterilecek hale getirir.

Kontrolü model değil kod yapar: alıntı belgede yoksa found=False döner ve arayüz bunu yazar.
"""
import io
import os
import re
import threading
import unicodedata
from typing import Dict, List, Optional, Tuple

import pandas as pd
import pypdfium2 as pdfium
from langchain_chroma import Chroma
from PIL import Image, ImageChops, ImageDraw

from core.config import VECTOR_DB_PATH, embedding_model
from core.logger import logger
from core.unit_converter import parse_number
from ingestion.processor import STRUCTURED_STORE

INPUT_DIR = os.path.join(os.getcwd(), "data", "inputs")
MIN_QUOTE_CHARS = 6
HIGHLIGHT = (255, 232, 120)
_pdf_lock = threading.Lock()  # pdfium aynı anda birden fazla thread'den çağrılamaz


def _compact(text: str) -> Tuple[str, List[int]]:
    """Boşluk ve tırnak farklarını yok sayar; her karakterin asıl konumunu da döndürür."""
    chars, positions = [], []
    for i, ch in enumerate(text):
        if ch.isspace() or ch in "\"'“”‘’\ufffe\u00ad":
            continue
        chars.append(unicodedata.normalize("NFKC", ch).lower()[:1])  # CO₂ ile CO2 aynı sayılsın
        positions.append(i)
    return "".join(chars), positions


def find_quote(text: str, quote: str) -> Optional[Tuple[int, int]]:
    """Alıntının metindeki (başlangıç, bitiş) konumu; yoksa None."""
    haystack, positions = _compact(text)
    needle, _ = _compact(quote.strip(" .…\"'“”"))
    if len(needle) < MIN_QUOTE_CHARS:
        return None
    at = haystack.find(needle)
    if at < 0:
        return None
    return positions[at], positions[at + len(needle) - 1] + 1


def _check_pdf(path: str, quote: str) -> Optional[Dict]:
    with _pdf_lock:
        pdf = pdfium.PdfDocument(path)
        try:
            for number, page in enumerate(pdf, start=1):
                textpage = page.get_textpage()
                hit = find_quote(textpage.get_text_range(), quote)
                if hit is None:
                    continue
                count = textpage.count_rects(hit[0], hit[1] - hit[0])
                rects = [textpage.get_rect(i) for i in range(count)]
                return {"page": number, "image": _clip(page, rects)}
        finally:
            pdf.close()
    return None


def _clip(page, rects, scale: float = 2.5, margin: float = 7) -> bytes:
    """Alıntının olduğu satırları sarıyla işaretleyip sayfadan keser."""
    width, height = page.get_size()
    image = page.render(scale=scale).to_pil().convert("RGB")
    marker = Image.new("RGB", image.size, "white")
    draw = ImageDraw.Draw(marker)
    for left, bottom, right, top in rects:
        draw.rectangle([(left - 2) * scale, (height - top - 2) * scale,
                        (right + 2) * scale, (height - bottom + 2) * scale], fill=HIGHLIGHT)
    image = ImageChops.multiply(image, marker)
    top = max(0, height - max(r[3] for r in rects) - margin)
    bottom = min(height, height - min(r[1] for r in rects) + margin)
    out = io.BytesIO()
    image.crop((int(52 * scale), int(top * scale), int((width - 52) * scale), int(bottom * scale))).save(out, "PNG")
    return out.getvalue()


def _numbers(text: str) -> set:
    """Metindeki 100 ve üzeri sayılar; küçükler (gün, sayfa, yüzde) ayırt edici değil. Tarih gibi sayı olmayanlar atlanır."""
    found = set()
    for number in re.findall(r"\d[\d.,\u202f\u00a0]*\d", text or ""):
        try:
            found.add(parse_number(number))
        except ValueError:
            continue
    return {n for n in found if n >= 100}


def _check_table(name: str, quote: str, answer: str = "") -> Optional[Dict]:
    """
    Kullanılan satırı tablolarda bulur; bir üst ve bir alt satırla birlikte döndürür.
    Önce satır adına bakar ("Kasım" veya "Kasım toplam su"), olmazsa alıntıdaki sayıyı hücrelerde arar.
    Aynı satır adı birden çok tabloda varsa, yalnızca cevapta kullanılan sayıları içeren satırlar kalır.
    """
    wanted, _ = _compact(quote)
    if not wanted:
        return None
    numbers, used = _numbers(quote), _numbers(answer)
    parsed = [pd.read_html(io.StringIO(markup), header=None)[0].astype(str).values.tolist() for markup in STRUCTURED_STORE[name]]

    def by_label(row):
        label, _ = _compact(row[0])
        return len(label) > 3 and wanted.startswith(label)

    def has(row, wanted_numbers):
        return any(cell.replace(".", "", 1).isdigit() and float(cell) in wanted_numbers for cell in row[1:])

    def by_number(row):
        return has(row, numbers)

    for matches in (lambda row: _compact(row[0])[0] == wanted, by_label, by_number):
        tables = []
        all_hits = [[i for i, row in enumerate(rows) if i > 0 and matches(row)] for rows in parsed]
        used_hits = [[i for i in hits if has(rows[i], used)] for rows, hits in zip(parsed, all_hits)]
        for rows, hits in zip(parsed, used_hits if any(used_hits) else all_hits):
            near = sorted({j for i in hits for j in (i - 1, i, i + 1) if 1 <= j < len(rows)})
            if hits:
                tables.append({"header": rows[0], "rows": [(j, rows[j], j in hits) for j in near]})
        if tables:
            return {"tables": tables, "used": any(used_hits)}
    return None


def _check_web(url: str, quote: str) -> Optional[Dict]:
    store = Chroma(collection_name="web_content", embedding_function=embedding_model, persist_directory=VECTOR_DB_PATH)
    for text in store.get(where={"source": url})["documents"]:
        hit = find_quote(text, quote)
        if hit:
            start, end = hit
            # Alıntının bulunduğu satır gösterilir; satır uzunsa kelime ortasından kesilmez
            before, after = text[:start].split("\n")[-1], text[end:].split("\n")[0]
            if len(before) > 80:
                before = "… " + before[-80:].partition(" ")[2]
            if len(after) > 80:
                after = after[:80].rpartition(" ")[0] + " …"
            return {"text": (before, text[start:end], after)}
    return None


def known_files() -> List[str]:
    """Yüklenmiş belgelerin adları."""
    stored = os.listdir(INPUT_DIR) if os.path.isdir(INPUT_DIR) else []
    return list(dict.fromkeys([*STRUCTURED_STORE, *(f for f in stored if f.lower().endswith(".pdf"))]))


def _check(name: str, quote: str, answer: str) -> Optional[Dict]:
    if name in STRUCTURED_STORE:
        return _check_table(name, quote, answer)
    if re.match(r"https?://", name):
        return _check_web(name, quote)
    path = os.path.join(INPUT_DIR, os.path.basename(name))
    return _check_pdf(path, quote) if name.lower().endswith(".pdf") and os.path.exists(path) else None


def check_sources(sources, answer: str = "") -> List[Dict]:
    """Modelin verdiği her kaynağı asıl belgede doğrular. Dosya adı yanlışsa alıntıyı eldeki belgelerde arar."""
    checked = []
    for item in sources if isinstance(sources, list) else []:
        if not isinstance(item, dict):
            continue
        name, quote = str(item.get("file") or "").strip(), str(item.get("quote") or "").strip()
        if not name:
            continue
        files = known_files()
        candidates = [name] if name in files or name.startswith("http") else files
        result = None
        for candidate in candidates:
            try:
                result = _check(candidate, quote, answer)
            except Exception as e:
                logger.warning(f"Kaynak kontrol edilemedi ({candidate}): {e}")
            if result:
                name = candidate
                break
        entry = {"file": name, "quote": quote, "found": result is not None, **(result or {})}
        if entry not in checked:
            checked.append(entry)
    # Cevaptaki sayıları taşıyan satır varken, aynı dosyadan sayısı kullanılmayan satırlar gösterilmez
    used_files = {c["file"] for c in checked if c.get("used")}
    return [c for c in checked if c.get("used", True) or c["file"] not in used_files]
