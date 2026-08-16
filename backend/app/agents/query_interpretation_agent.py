"""Query Interpretation Agent – understands natural language questions using Pydantic & Structured Output."""
from __future__ import annotations

import json
import re
import unicodedata
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

from app.config import get_settings
from app.database import SessionLocal
from app.routers.settings import get_agent_model_config


def _strip_accents(text: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", text)
        if unicodedata.category(c) != "Mn"
    ).lower()


_TOP_N_RE = re.compile(
    r"\b(?:top|os|as|que|quais)\s+(\d+)\b"
    r"|\b(\d+)\s+(?:maiores|melhores|primeiros|mais\s+altos)\b",
    re.IGNORECASE,
)

# Comparison thresholds ("maiores que 100", "acima de 5") are filters, not ranks.
_COMPARISON_THRESHOLD_RE = re.compile(
    r"\b(?:maior(?:es)?|menor(?:es)?|mais|acima|superior|inferior|igual|menos)"
    r"\s+(?:de|do|da|que|a)\s+\d+",
    re.IGNORECASE,
)


def _extract_top_n(question: str) -> int | None:
    """Extract an explicit Top-N number from natural language (e.g. 'que 3 fornecedores', 'top 5', 'os 3 maiores')."""
    if _COMPARISON_THRESHOLD_RE.search(question):
        return None
    m = _TOP_N_RE.search(question)
    if m:
        return int(m.group(1) or m.group(2))
    return None


_ID_TOKENS = (
    "id", "codigo", "código", "cnpj", "cpf", "nif", "uuid", "chave",
    "numero", "número", "serie", "série", "inscricao", "inscrição",
    "ie", "modelo", "telefone", "whatsapp", "email", "placa",
)


def _prefer_names(candidates: list[str]) -> list[str]:
    """Prefer descriptive name columns over identifier columns for grouping.

    e.g. for "qual fornecedor recebeu maior valor" both 'RAZÃO SOCIAL EMITENTE' and
    'CPF/CNPJ Emitente' may match "emitente"; the name column must win (and the fiscal
    id be dropped) so the bar chart x-axis shows the supplier name, not the id.
    """
    def is_id(col: str) -> bool:
        lower = _strip_accents(col)
        return any(tok in lower for tok in _ID_TOKENS)

    names = [c for c in candidates if not is_id(c)]
    if names:
        return names[:2]
    return candidates[:2]


def _fallback_intent(question: str, metadata: dict) -> dict:
    """Deterministic keyword-based intent extraction, used when the LLM is unavailable."""
    columns = metadata.get("columns", []) or []
    q = _strip_accents(question)

    numeric = [
        c["name"] for c in columns
        if any(t in _strip_accents(str(c.get("dtype") or ""))
               for t in ("int", "float", "number", "numeric"))
    ]
    datetime_cols = [
        c["name"] for c in columns
        if any(t in _strip_accents(str(c.get("dtype") or ""))
               for t in ("datetime", "date"))
    ]
    categorical = [c["name"] for c in columns if c["name"] not in numeric and c["name"] not in datetime_cols]

    def _match_groupby() -> list[str]:
        matched = []
        for c in categorical:
            if _strip_accents(c) in q:
                matched.append(c)
        if matched:
            return _prefer_names(matched)

        # Semantic synonym fallback when the literal column name is not in the
        # question (e.g. "fornecedor" → "RAZÃO SOCIAL EMITENTE", "cidade" → "MUNICÍPIO").
        synonym_map = {
            "fornecedor": ("fornecedor", "emitente", "razão", "razao", "nome"),
            "cidade": ("cidade", "município", "municipio", "local", "distrito"),
            "regiao": ("regiao", "região", "estado", "uf"),
            "cliente": ("cliente", "destinatário", "destinatario", "comprador"),
            "categoria": ("categoria", "categoria", "tipo", "produto", "natureza"),
            "produto": ("produto", "descricao", "descrição", "ncm", "serviço", "servico"),
            "vendedor": ("vendedor", "representante", "colaborador", "funcionário", "funcionario"),
            "pais": ("pais", "país"),
            "marca": ("marca", "fabricante"),
        }
        for col in categorical:
            c_lower = _strip_accents(col)
            for _, keywords in synonym_map.items():
                if any(kw in c_lower for kw in keywords) and any(kw in q for kw in keywords):
                    matched.append(col)
                    break
            if len(matched) >= 2:
                break
        return _prefer_names(matched[:2])

    def _match_metric() -> list[str]:
        if not numeric:
            return []
        for col in numeric:
            c_lower = _strip_accents(col)
            if any(k in c_lower for k in ("valor", "total", "preco", "preço", "quantidade", "unidades",
                                          "venda", "receita", "custo", "montante", "saldo", "soma")):
                return [col]
        return numeric[:1]

    intent: dict = {
        "intent": "general",
        "metrics": [],
        "filters": {},
        "groupby": [],
        "top_n": None,
        "columns_needed": [],
        "time_column": None,
    }

    has_quantifier = any(
        k in q for k in (
            "total", "soma", "media", "maximo", "minimo", "maior", "menor",
            "mais", "top", "quantos", "média",
        )
    )

    # Time trend
    if any(k in q for k in (
        "evolucao", "evoluiu", "evolucao", "ao longo do tempo", "tendencia",
        "temporal", "mensal", "por mes", "por ano", "series temporal", "serie temporal",
    )) and datetime_cols:
        intent.update({
            "intent": "time_series",
            "time_column": datetime_cols[0],
            "metrics": _match_metric(),
        })
        return intent

    # Proportion / share
    if any(k in q for k in ("partilha", "proporcao", "percentagem", "percentual", "share", "quota")):
        intent.update({
            "intent": "proportion",
            "metrics": _match_metric(),
            "groupby": _match_groupby(),
        })
        return intent

    # Top N
    top_n = _extract_top_n(question)
    if top_n:
        intent.update({
            "intent": "top_n",
            "top_n": top_n,
            "metrics": _match_metric(),
            "groupby": _match_groupby(),
        })
        return intent

    # Aggregation / comparison over a categorical column
    groupby = _match_groupby()
    if groupby and (has_quantifier or "por" in q):
        top_n = _extract_top_n(question)
        intent.update({
            "intent": "aggregation",
            "metrics": _match_metric(),
            "groupby": groupby,
        })
        if top_n:
            intent["intent"] = "top_n"
            intent["top_n"] = top_n
        elif (not _COMPARISON_THRESHOLD_RE.search(question)
              and any(k in q for k in ("maior", "maiores", "menor", "menores", "top", "mais alto", "mais altos", "mais", "maioria", "comprou mais"))):
            # Ranking question without an explicit number → default top 10 chart.
            intent["intent"] = "top_n"
            intent["top_n"] = 10
        return intent

    # Textual summary request
    if any(k in q for k in ("texto", "resumo", "conclusoes", "sintese", "resume", "resumir")):
        intent["intent"] = "general"
        intent["metrics"] = _match_metric()
        intent["text_requested"] = True
        return intent

    # Plain "qual X recebeu maior valor" (no explicit por/groupby) → infer groupby+metric.
    if has_quantifier:
        gb = _match_groupby()
        if gb:
            top_n = _extract_top_n(question)
            intent.update({
                "intent": "aggregation",
                "metrics": _match_metric(),
                "groupby": gb,
            })
            if top_n:
                intent["intent"] = "top_n"
                intent["top_n"] = top_n
            elif (not _COMPARISON_THRESHOLD_RE.search(question)
                  and any(k in q for k in ("maior", "maiores", "menor", "menores", "top", "mais alto", "mais altos", "mais", "maioria", "comprou mais"))):
                intent["intent"] = "top_n"
                intent["top_n"] = 10
            return intent

    return intent


class AnalysisIntent(BaseModel):
    intent: str = Field(
        default="general",
        description="Tipo de intenção: aggregation, filter, comparison, trend, top_n, anomaly, general",
    )
    metrics: list[str] = Field(
        default_factory=list,
        description="Lista de colunas numéricas a analisar ou somar",
    )
    filters: dict[str, str] = Field(
        default_factory=dict,
        description="Mapeamento de filtro coluna -> valor desejado",
    )
    groupby: list[str] = Field(
        default_factory=list,
        description="Lista de colunas para agrupar (ex: categoria, região)",
    )
    top_n: int | None = Field(
        default=None,
        description="Número inteiro para ranking Top N (ex: 5, 10)",
    )
    columns_needed: list[str] = Field(
        default_factory=list,
        description="Lista de todas as colunas necessárias para a consulta",
    )
    time_column: str | None = Field(
        default=None,
        description="Nome da coluna de data/hora se a pergunta for de tendência temporal",
    )


class QueryInterpretationAgent:
    """Parse user question into structured analysis intent using LLM and Pydantic."""

    def __init__(self, model_name: str | None = None):
        settings = get_settings()

        if not model_name:
            try:
                db = SessionLocal()
                try:
                    cfg = get_agent_model_config(db, "QueryInterpretationAgent")
                    model_name = cfg["model_name"]
                finally:
                    db.close()
            except Exception:
                model_name = settings.openrouter_model

        self.model_name = model_name or settings.openrouter_model
        self.llm = ChatOpenAI(
            openai_api_key=settings.openrouter_api_key,
            openai_api_base="https://openrouter.ai/api/v1",
            model_name=self.model_name,
            temperature=0,
            max_tokens=512,
        )

    def run(self, question: str, metadata: dict) -> dict:
        """Parse natural language question into structured analysis intent dict."""
        columns_info = json.dumps(
            [{"name": c["name"], "dtype": c["dtype"], "description": c["description"]}
             for c in metadata.get("columns", [])],
            ensure_ascii=False,
        )

        system = (
            "Você é um especialista em análise de dados e SQL/Pandas. "
            "Analise a pergunta do utilizador e extraia a intenção de análise estruturada. "
            f"Colunas disponíveis no dataset: {columns_info}"
        )
        human = f"Pergunta do utilizador: {question}"

        intent_dict = {
            "intent": "general",
            "metrics": [],
            "filters": {},
            "groupby": [],
            "top_n": None,
            "columns_needed": [],
            "time_column": None,
            "raw_question": question,
        }

        # Try using LangChain structured output
        try:
            structured_llm = self.llm.with_structured_output(AnalysisIntent)
            parsed: AnalysisIntent = structured_llm.invoke(
                [SystemMessage(content=system), HumanMessage(content=human)]
            )
            intent_dict.update(parsed.model_dump())
        except Exception:
            # Fallback to direct prompt JSON parse if structured_output fails on specific OpenRouter models
            try:
                json_system = (
                    system + "\nResponda APENAS com JSON válido correspondente à intenção da análise."
                )
                response = self.llm.invoke([SystemMessage(content=json_system), HumanMessage(content=human)])
                raw = response.content.strip()
                if raw.startswith("```"):
                    raw = raw.split("```")[1]
                    if raw.startswith("json"):
                        raw = raw[4:]
                data = json.loads(raw)
                intent_dict.update(data)
            except Exception:
                # Deterministic fallback when the LLM is unavailable (e.g. no credits)
                intent_dict.update(_fallback_intent(question, metadata))

        intent_dict["raw_question"] = question
        return intent_dict
