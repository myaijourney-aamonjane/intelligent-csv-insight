"""Automated tests for query intent fallback and Top-N analysis correctness.

Covers the reported bug: "Que 3 fornecedores receberam maior valor" must return
the top 3 suppliers by value (ranked), not every supplier in arbitrary order.

Run with:
    .\\venv\\Scripts\\python.exe -m pytest tests/test_query_pipeline_fallback.py
"""
import sys
from pathlib import Path

import pandas as pd

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.agents.query_interpretation_agent import _extract_top_n, _fallback_intent
from app.agents.data_analysis_agent import DataAnalysisAgent


_SUPPLIER_METADATA = {
    "columns": [
        {"name": "fornecedor", "dtype": "string"},
        {"name": "valor", "dtype": "number"},
    ]
}


def _supplier_df() -> pd.DataFrame:
    return pd.DataFrame({
        "fornecedor": ["Acme", "Beta", "Gama", "Delta", "Epsilon", "Zeta"],
        "valor": [100, 900, 300, 700, 500, 200],
    })


def test_extract_top_n_patterns():
    assert _extract_top_n("Que 3 fornecedores receberam maior valor") == 3
    assert _extract_top_n("top 5 vendas por região") == 5
    assert _extract_top_n("os 3 maiores clientes") == 3
    assert _extract_top_n("quais as 2 categorias com menos vendas") == 2
    assert _extract_top_n("quantos fornecedores existem?") is None
    assert _extract_top_n("qual o total de vendas?") is None


def test_extract_top_n_ignores_comparison_thresholds():
    assert _extract_top_n("mostra vendas maiores que 100") is None
    assert _extract_top_n("fornecedores com valor acima de 5") is None
    assert _extract_top_n("vendas inferiores a 10") is None


def test_fallback_intent_detects_top_n():
    intent = _fallback_intent("Que 3 fornecedores receberam maior valor", _SUPPLIER_METADATA)
    assert intent["intent"] == "top_n"
    assert intent["top_n"] == 3
    assert intent["groupby"] == ["fornecedor"]
    assert intent["metrics"] == ["valor"]


def test_execute_fallback_top_n_ranks_correctly():
    intent = _fallback_intent("Que 3 fornecedores receberam maior valor", _SUPPLIER_METADATA)
    res = DataAnalysisAgent()._execute_fallback(_supplier_df(), intent)
    suppliers = [r["fornecedor"] for r in res["data"]]
    values = [r["valor"] for r in res["data"]]
    assert suppliers == ["Beta", "Delta", "Epsilon"]
    assert values == sorted(values, reverse=True)
    assert "Top 3" in res["summary_text"]


def test_execute_fallback_recovers_top_n_from_raw_question():
    # Intent extraction (LLM) missed top_n, but the raw question carries the number.
    intent = {
        "intent": "aggregation",
        "metrics": ["valor"],
        "groupby": ["fornecedor"],
        "top_n": None,
        "raw_question": "Que 3 fornecedores receberam maior valor",
    }
    res = DataAnalysisAgent()._execute_fallback(_supplier_df(), intent)
    assert [r["fornecedor"] for r in res["data"]] == ["Beta", "Delta", "Epsilon"]


def test_execute_fallback_sorts_desc_for_maior():
    intent = {
        "intent": "aggregation",
        "metrics": ["valor"],
        "groupby": ["fornecedor"],
        "top_n": None,
        "raw_question": "Que fornecedor recebeu maior valor",
    }
    res = DataAnalysisAgent()._execute_fallback(_supplier_df(), intent)
    assert [r["fornecedor"] for r in res["data"]] == ["Beta", "Delta", "Epsilon", "Gama", "Zeta", "Acme"]


def test_execute_fallback_sorts_asc_for_menor():
    intent = {
        "intent": "aggregation",
        "metrics": ["valor"],
        "groupby": ["fornecedor"],
        "top_n": None,
        "raw_question": "Que fornecedores receberam menor valor",
    }
    res = DataAnalysisAgent()._execute_fallback(_supplier_df(), intent)
    assert [r["fornecedor"] for r in res["data"]] == ["Acme", "Zeta", "Gama", "Epsilon", "Delta", "Beta"]


def test_execute_fallback_plain_aggregation_keeps_desc_ranking():
    # Non-ranking question still gets a deterministic (descending) order.
    intent = {
        "intent": "aggregation",
        "metrics": ["valor"],
        "groupby": ["fornecedor"],
        "top_n": None,
        "raw_question": "Mostra o total de vendas por fornecedor",
    }
    res = DataAnalysisAgent()._execute_fallback(_supplier_df(), intent)
    values = [r["valor"] for r in res["data"]]
    assert values == sorted(values, reverse=True)