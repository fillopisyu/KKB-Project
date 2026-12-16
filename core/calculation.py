"""
Hesabı model değil kod yapar.

Model sonucu yazmaz; formülü verir ve sonucun yerine [HESAP] koyar. Burada formül güvenli
biçimde hesaplanır ve sonuç Türkçe sayı yazımıyla yerine konur.
"""
import ast
import operator
import re
from typing import Any, Dict

from core.unit_converter import parse_number

PLACEHOLDER = "[HESAP]"
_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.USub: operator.neg, ast.UAdd: operator.pos}


def evaluate(expression: str) -> float:
    """Yalnızca sayı, dört işlem ve parantez kabul eder; başka her şeyde ValueError verir."""
    def walk(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
            return _OPS[type(node.op)](walk(node.left), walk(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
            return _OPS[type(node.op)](walk(node.operand))
        raise ValueError(f"Desteklenmeyen ifade: {expression}")

    cleaned = expression.replace("×", "*").replace("÷", "/").replace("−", "-").replace("–", "-").strip()
    # Model bazen Türkçe binlik noktasını formülde de kullanıyor: 7.241 -> 7241
    cleaned = re.sub(r"(?<![\d.])[1-9]\d{0,2}(?:\.\d{3})+(?![\d.])", lambda m: m.group().replace(".", ""), cleaned)
    if len(cleaned) > 300:
        raise ValueError("Formül çok uzun")
    try:
        return float(walk(ast.parse(cleaned, mode="eval").body))
    except (SyntaxError, ZeroDivisionError) as e:
        raise ValueError(str(e))


def format_tr(value: float) -> str:
    """5200.0 -> 5.200, 25.146 -> 25,1"""
    text = f"{value:,.1f}".removesuffix(".0")
    return text.replace(",", " ").replace(".", ",").replace(" ", ".")


def pretty(expression: str) -> str:
    """Formülü ekranda okunur hale getirir."""
    def show(match):
        number = match.group()
        if "." not in number or re.fullmatch(r"[1-9]\d{0,2}(\.\d{3})+", number):
            return format_tr(float(number.replace(".", "")))
        return number.replace(".", ",")

    text = re.sub(r"\d+(?:\.\d+)*", show, expression)
    return re.sub(r"\s+", " ", text.replace("*", " × ").replace("/", " ÷ ").replace("-", " − ").replace("+", " + ")).strip()


def _replace_close_numbers(text: str, value: float, tolerance: float) -> str:
    """Modelin kendi yuvarladığı sonucu (42,81 veya 728.5) kodun sonucuyla değiştirir."""
    def swap(match):
        # "42,809" hem 42809 hem 42,809 diye okunabilir, ikisine de bak
        readings = [match.group().replace(".", "").replace(",", "."), match.group()]
        for number in readings:
            try:
                read = float(number) if number is readings[0] else parse_number(number)
            except ValueError:
                continue
            if value and abs(read - value) / abs(value) <= tolerance:
                return format_tr(value)
        return match.group()
    return re.sub(r"\d[\d.,]*\d|\d", swap, text)


def apply_calculation(result: Dict[str, Any]) -> Dict[str, Any]:
    """Formülü hesaplar ve sonucu cevaba yazar. Cevaptaki sayı formülle tutmuyorsa calculation_mismatch=True olur."""
    evidence = result.get("evidence")
    if not isinstance(evidence, dict):
        return result
    expression = str(evidence.get("calculation") or "").strip()
    answer, proof = str(result.get("suggested_value") or ""), str(evidence.get("proof") or "")
    evidence["calculation"] = ""
    try:
        value = evaluate(expression)
    except ValueError:
        if PLACEHOLDER in answer + proof:
            result["confidence_score"] = min(int(result.get("confidence_score") or 0), 30)
        result["suggested_value"] = answer.replace(PLACEHOLDER, "(hesaplanamadı)")
        evidence["proof"] = proof.replace(PLACEHOLDER, "(hesaplanamadı)")
        return result
    shown = format_tr(value)
    answer = _replace_close_numbers(answer.replace(PLACEHOLDER, shown), value, 0.01)
    result["suggested_value"] = answer
    result["calculation_mismatch"] = shown not in answer
    evidence["proof"] = _replace_close_numbers(proof.replace(PLACEHOLDER, shown), value, 0.003)
    evidence["calculation"] = f"{pretty(expression)} = {shown}"
    return result
