"""Hesap ve kaynak kontrolü testleri (model veya internet gerektirmez)."""
import os
import pytest

os.environ.setdefault("MIA_API_KEY", "test")  # testler modele gitmez, ayar dosyası boş anahtarı kabul etmiyor

from core.answer_check import find_problems
from core.calculation import apply_calculation, evaluate, format_tr, pretty
from core.source_check import find_quote
from core.unit_converter import parse_number


@pytest.mark.parametrize("text, value", [("3.180", 3180), ("3,180", 3180), ("1.234,5", 1234.5), ("1,234.56", 1234.56), ("0,35", 0.35), ("12.5", 12.5)])
def test_parse_number(text, value):
    assert parse_number(text) == value


def test_calculation_uses_exact_values():
    result = apply_calculation({"suggested_value": "[HESAP] puan", "evidence": {"calculation": "35 - 24300 / 246600 * 100", "proof": "Artış [HESAP] puan"}})
    assert result["suggested_value"] == "25,1 puan"
    assert result["evidence"]["calculation"] == "35 − 24.300 ÷ 246.600 × 100 = 25,1"


@pytest.mark.parametrize("bad", ["__import__('os').getcwd()", "2 ** 999999", "1 / 0", "a + 1", ""])
def test_unsafe_or_broken_formula_is_rejected(bad):
    with pytest.raises(ValueError):
        evaluate(bad)


def test_turkish_thousands_in_formula():
    assert round(evaluate("5.276 * 1000 / 7.241"), 1) == 728.6
    assert pretty("5.276 * 1000 / 7.241") == "5.276 × 1.000 ÷ 7.241"
    assert evaluate("12.5 * 2") == 25


def test_missing_formula_lowers_confidence():
    result = apply_calculation({"suggested_value": "[HESAP] kg", "confidence_score": 95, "evidence": {"calculation": "", "proof": ""}})
    assert result["confidence_score"] == 30 and "[HESAP]" not in result["suggested_value"]


def test_code_result_replaces_rounded_number():
    result = apply_calculation({"suggested_value": "Kasım, 42,81 m³/ton", "evidence": {"calculation": "25600 / 598", "proof": ""}})
    assert result["suggested_value"] == "Kasım, 42,8 m³/ton" and not result["calculation_mismatch"]


def test_missing_unit_conversion_is_caught():
    result = apply_calculation({"suggested_value": "[HESAP] kg", "evidence": {"calculation": "5276 / 7241", "proof": ""}})
    result["sources"] = [{"file": "r.pdf", "quote": "emisyonlarımız 3.180 ton CO2e", "found": True}]
    assert any("1000" in p for p in find_problems("Bir ton kumaş için kaç kg CO2e?", result))
    fixed = apply_calculation({"suggested_value": "[HESAP] kg", "evidence": {"calculation": "5276 * 1000 / 7241", "proof": ""}})
    fixed["sources"] = result["sources"]
    assert find_problems("Bir ton kumaş için kaç kg CO2e?", fixed) == [] and fixed["suggested_value"] == "728,6 kg"


def test_number_format():
    assert [format_tr(v) for v in (5200, 728.63, 3180000, 0.25)] == ["5.200", "728,6", "3.180.000", "0,2"]


def test_find_quote_ignores_line_breaks_but_not_words():
    text = "Su tüketimimiz 241.400 m³ olarak\r\ngerçekleşmiştir. Başka cümle."
    start, end = find_quote(text, "241.400 m³ olarak gerçekleşmiştir.")
    assert text[start:end].startswith("241.400")
    assert find_quote(text, "240.000 m³ olarak gerçekleşmiştir") is None


def test_co2_subscript_matches_plain_text():
    assert find_quote("Kapsam 1 emisyonlarımız 3.180 ton CO2e olmuştur.", "Kapsam\u202f1 emisyonlarımız 3.180 ton CO₂e") is not None


def test_only_rows_used_in_the_answer_are_highlighted(monkeypatch):
    import core.source_check as sc
    water = "<table><tr><td>Ay</td><td>Su</td></tr><tr><td>Kasım</td><td>25600</td></tr></table>"
    power = "<table><tr><td>Ay</td><td>Elektrik</td></tr><tr><td>Kasım</td><td>402</td></tr></table>"
    monkeypatch.setitem(sc.STRUCTURED_STORE, "t.xlsx", [water, power])
    found = sc.check_sources([{"file": "t.xlsx", "quote": "Kasım"}], "25.600 ÷ 598 = 42,8")
    assert [t["header"] for t in found[0]["tables"]] == [["Ay", "Su"]]


def test_result_with_three_decimals_is_shortened():
    result = apply_calculation({"suggested_value": "Kasım, 42,809 m³/ton", "evidence": {"calculation": "25600 / 598", "proof": ""}})
    assert result["suggested_value"] == "Kasım, 42,8 m³/ton"


def test_already_converted_value_passes():
    result = apply_calculation({"suggested_value": "[HESAP] kg", "evidence": {"calculation": "5276000 / 7241", "proof": ""}})
    result["sources"] = [{"file": "r.pdf", "quote": "emisyonlarımız 3.180 ton CO2e", "found": True}]
    assert find_problems("Bir ton kumaş için kaç kg CO2e?", result) == []


def test_new_version_of_a_file_replaces_the_old_one(monkeypatch, tmp_path):
    import ingestion.processor as pr
    from langchain_core.documents import Document
    from langchain_core.embeddings import DeterministicFakeEmbedding

    monkeypatch.setattr(pr, "VECTOR_DB_PATH", str(tmp_path / "db"))
    monkeypatch.setattr(pr, "embedding_model", DeterministicFakeEmbedding(size=8))
    pr.save_vectors([Document("eski", metadata={"source": "r.pdf"}), Document("başka", metadata={"source": "b.pdf"})])
    pr.save_vectors([Document("yeni", metadata={"source": "r.pdf"})])
    db = pr.Chroma(persist_directory=pr.VECTOR_DB_PATH, embedding_function=pr.embedding_model)
    assert sorted(db.get()["documents"]) == ["başka", "yeni"]


def test_unused_row_is_dropped_when_a_used_row_exists(monkeypatch):
    import core.source_check as sc
    water = "<table><tr><td>Ay</td><td>Su</td></tr><tr><td>Ocak</td><td>19500</td></tr><tr><td>2025 YILI TOPLAM</td><td>246600</td></tr></table>"
    monkeypatch.setitem(sc.STRUCTURED_STORE, "t.xlsx", [water])
    sources = [{"file": "t.xlsx", "quote": "2025 YILI TOPLAM"}, {"file": "t.xlsx", "quote": "Ocak"}]
    assert [c["quote"] for c in sc.check_sources(sources, "246.600 − 241.400 = 5.200")] == ["2025 YILI TOPLAM"]
    assert len(sc.check_sources(sources, "Hayır")) == 2


def test_web_excerpt_is_not_cut_inside_a_word(monkeypatch):
    import core.source_check as sc
    page = "Bu sayfa yalnızca tanıtım içindir.\nŞirket olarak payı yüzde 35'e çıkarmayı hedefliyoruz. " + "uzunkelime " * 20
    class Store:
        def __init__(self, **_): pass
        def get(self, **_): return {"documents": [page]}
    monkeypatch.setattr(sc, "Chroma", Store)
    before, hit, after = sc._check_web("http://x/", "payı yüzde 35'e çıkarmayı hedefliyoruz")["text"]
    assert before == "Şirket olarak " and hit.startswith("payı") and after.endswith("uzunkelime …")


def test_empty_reply_is_retried_elsewhere(monkeypatch):
    from langchain_core.messages import AIMessage
    from langchain_core.outputs import ChatGeneration, ChatResult
    from langchain_openai import ChatOpenAI
    import core.config as config

    calls = []

    def fake(self, *args, **kwargs):
        calls.append(kwargs)
        return ChatResult(generations=[ChatGeneration(message=AIMessage("" if len(calls) < 3 else "tamam"))])

    monkeypatch.setattr(ChatOpenAI, "_generate", fake)
    model = config.RetryEmptyChat(model="x", api_key="x")
    assert model.invoke("soru").content == "tamam"
    assert len(calls) == 3 and calls[1]["extra_body"] is None and calls[2]["temperature"] > calls[1]["temperature"]


def test_answer_without_sources_is_sent_back():
    evidence = {"calculation": "", "proof": ""}
    assert find_problems("Soru?", {"suggested_value": "728,6 kg", "evidence": evidence, "sources": []})
    assert find_problems("Soru?", {"suggested_value": "Belgelerde bulunamadı", "evidence": evidence, "sources": []}) == []


def test_dates_in_the_answer_do_not_break_the_row_search(monkeypatch):
    import core.source_check as sc
    water = "<table><tr><td>Ay</td><td>Su</td></tr><tr><td>2025 YILI TOPLAM</td><td>246600</td></tr></table>"
    monkeypatch.setitem(sc.STRUCTURED_STORE, "t.xlsx", [water])
    assert sc.check_sources([{"file": "t.xlsx", "quote": "2025 YILI TOPLAM"}], "31.12.2025 ve 1.2.3 için 246.600")[0]["found"]
