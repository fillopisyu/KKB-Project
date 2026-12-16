"""
Modelin cevabını kodla denetler. Sorun varsa modele geri gönderilecek cümleleri döndürür.
"""
import re
from typing import Any, Dict, List

SMALL_TO_BIG = {"kg": "ton", "kwh": "mwh", "litre": "m³"}


def find_problems(question: str, result: Dict[str, Any]) -> List[str]:
    evidence = result.get("evidence") if isinstance(result.get("evidence"), dict) else {}
    formula = evidence.get("calculation") or ""
    problems = [
        f'"{s["quote"]}" alıntısı {s["file"]} içinde birebir bulunamadı. Kaynaktaki cümleyi veya satır adını aynen kopyala.'
        for s in result.get("sources", []) if not s["found"]
    ]
    answered = result.get("suggested_value") or result.get("selected_id") or result.get("selected_ids")
    if answered and "bulunamadı" not in str(result.get("suggested_value")).lower() and not result.get("sources"):
        problems.append('"sources" listesi boş. Cevapta kullandığın her cümleyi veya tablo satırını dosya adıyla birlikte yaz.')
    if result.get("calculation_mismatch"):
        problems.append(f"Cevaptaki sayı formülün sonucuyla tutmuyor. Formül: {formula}. Cevapta sonuç yerine [HESAP] yaz.")
    if formula:
        wanted = question.lower()
        quoted = " ".join(s["quote"] for s in result.get("sources", [])).lower()
        for small, big in SMALL_TO_BIG.items():
            if re.search(rf"\b{small}\b", wanted) and re.search(rf"\d\s*{big}", quoted) and ".000" not in formula:
                problems.append(f"Soru {small} istiyor ama kaynaktaki değer {big}. Formülde 1000 ile çarpma eksik: {formula}")
    return problems
