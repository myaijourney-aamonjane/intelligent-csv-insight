"""Automated tests for the contextual follow-up question feature (proposal #1, series 2).

Covers:
  * dataset-aware suggestions never repeat questions already asked in the session;
  * accent-insensitive deduplication;
  * cached responses drop suggested-question blocks that repeat asked questions.

Run with:
    .\\venv\\Scripts\\python.exe -m pytest tests/test_follow_up_questions.py
"""
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.agents.insight_agent import InsightAgent
from app.agents.crew import _filter_cached_question_blocks
from app.services.suggestion_service import (
    _drop_asked,
    _norm_question,
    generate_suggested_questions,
)


_SAMPLE_METADATA = {
    "columns": [
        {"name": "id", "semantic_type": "identifier", "dtype": "int64"},
        {
            "name": "cidade",
            "semantic_type": "categorical",
            "dtype": "object",
            "top_values": ["Lisboa", "Porto", "Coimbra", "Faro"],
        },
        {"name": "vendas", "semantic_type": "numeric_continuous", "dtype": "float64"},
        {"name": "data", "semantic_type": "datetime", "dtype": "datetime64[ns]"},
    ]
}


def test_generated_questions_never_repeat_asked():
    asked = ["Qual o total de vendas por cidade?", "Faça uma análise geral dos dados"]
    asked_norm = {_norm_question(q) for q in asked}
    for refresh in range(6):
        out = generate_suggested_questions(
            _SAMPLE_METADATA, "vendas", refresh=refresh, asked_questions=asked
        )
        out_norm = {_norm_question(q) for q in out}
        assert not (out_norm & asked_norm), f"repetiu pergunta já feita: {out}"


def test_generated_questions_still_returned_when_all_asked():
    out = generate_suggested_questions(
        _SAMPLE_METADATA, "vendas", refresh=0, asked_questions=["Faça uma análise geral dos dados"]
    )
    assert out, "deve devolver pelo menos uma pergunta mesmo com todas excluídas"


def test_drop_asked_is_accent_insensitive():
    asked_set = {_norm_question("Qual e a media de vendas?")}
    questions = [
        "Qual é a média de vendas?",
        "Outra pergunta",
        "Faça uma análise geral dos dados",
    ]
    kept = _drop_asked(questions, asked_set, "Faça uma análise geral dos dados")
    assert "Qual é a média de vendas?" not in kept
    assert "Outra pergunta" in kept


def test_filter_cached_question_blocks_removes_asked():
    insights = [
        {"type": "text", "title": "Obs", "text": "x"},
        {
            "type": "questions",
            "title": "Perguntas Sugeridas",
            "questions": [
                "Qual a média de vendas?",
                "Compare Lisboa e Porto",
                "Como evoluiu vendas ao longo do tempo?",
            ],
        },
        {"type": "table", "title": "Tab", "columns": ["Métrica"], "rows": [["A"]]},
    ]
    filtered = _filter_cached_question_blocks(insights, ["Qual a média de vendas?"])
    assert len(filtered) == 3
    questions_block = next(b for b in filtered if b.get("type") == "questions")
    assert "Qual a média de vendas?" not in questions_block["questions"]
    assert "Compare Lisboa e Porto" in questions_block["questions"]


def test_filter_cached_question_blocks_drops_empty():
    insights = [
        {"type": "questions", "title": "Perguntas Sugeridas", "questions": ["Qual a média de vendas?"]}
    ]
    filtered = _filter_cached_question_blocks(insights, ["Qual a média de vendas?"])
    assert filtered == []


def test_filter_cached_question_blocks_ignores_without_asked():
    insights = [{"type": "questions", "questions": ["P1", "P2"]}]
    assert _filter_cached_question_blocks(insights, []) == insights
    assert _filter_cached_question_blocks([], ["P1"]) == []


def test_dedupe_questions_accent_insensitive():
    out = InsightAgent._dedupe_questions(
        "Qual é o total?",
        ["qual e o total?", "Nova pergunta"],
        ["qual e o total?"],
    )
    assert out == ["Nova pergunta"]