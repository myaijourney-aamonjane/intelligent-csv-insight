"""Insight Agent – generates automatic observations after each AI response.

Produces structured insight blocks so the UI can render text, tables, charts
or a combination of them instead of plain-text bullets only.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from app.config import get_settings
from app.database import SessionLocal
from app.routers.settings import get_agent_model_config


DESCRIPTIVE_METRICS = [
    "Contagem",
    "Valores Únicos",
    "Frequência",
    "Média",
    "Desvio Padrão",
    "Mínimo",
    "Q1 (25%)",
    "Mediana (50%)",
    "Q3 (75%)",
    "Máximo",
]

_NUMERIC_STATS_IDX = {
    "Média": lambda s: s.mean(),
    "Desvio Padrão": lambda s: s.std(),
    "Mínimo": lambda s: s.min(),
    "Q1 (25%)": lambda s: s.quantile(0.25),
    "Mediana (50%)": lambda s: s.median(),
    "Q3 (75%)": lambda s: s.quantile(0.75),
    "Máximo": lambda s: s.max(),
}

_DATE_TOKENS = ("data", "date", "mês", "mes", "ano", "periodo", "period", "time", "created", "updated", "datetime")

_PIE_TOKENS = (
    "partilha", "proporção", "proporcao", "percentagem", "percentual",
    "share", "percentage", "peso", "quota",
)

# Pie charts stay readable only with few slices.
_PIE_MAX_CATEGORIES = 6


def _is_date_series(s: pd.Series) -> bool:
    """Return True when the series values are real datetimes (beyond the column name)."""
    if pd.api.types.is_datetime64_any_dtype(s.dtype):
        return True
    sample = s.dropna().head(5)
    if sample.empty:
        return False
    try:
        parsed = pd.to_datetime(sample, errors="raise", format="mixed")
        return parsed.dtype == "datetime64[ns]"
    except Exception:
        return False


def _is_numeric_trend(label_col: str, s: pd.Series) -> bool:
    """Return True when numeric labels evolve monotonically (e.g. years) — a trend line.

    ``label_col`` is only used for the token fallback; dtype/monotonicity drive the decision.
    """
    if any(tok in str(label_col).lower() for tok in _DATE_TOKENS):
        return True
    if not pd.api.types.is_numeric_dtype(s.dtype):
        return False
    arr = s.dropna().astype(float)
    if len(arr) < 3:
        return False
    diff = arr.diff().dropna()
    if diff.empty:
        return False
    return bool((diff >= 0).all()) or bool((diff <= 0).all())


def _is_proportional(values: pd.Series) -> bool:
    """Return True when the metric looks like shares of a whole (percentages summing ~100 or fractions summing ~1).

    Bars remain the default for plain counts/comparisons; only proportion-like
    values produce pie charts.
    """
    vals = values.dropna().astype(float)
    if len(vals) == 0 or (vals < 0).any():
        return False
    total = vals.sum()
    if total <= 0:
        return False
    return abs(total - 100) <= 5 or abs(total - 1) <= 0.05


def _build_data_context(data: list[dict], columns: list[str]) -> str:
    """Build a compact, real-data context for the LLM: columns, frequent values and numeric ranges.

    Grounds the follow-up questions in the actual dataset, not just the response text.
    """
    if not data:
        return "Sem dados disponíveis."
    try:
        df = pd.DataFrame(data)
    except Exception:
        return "Sem dados disponíveis."
    if df.empty:
        return "Sem dados disponíveis."

    lines = [
        f"Total de registos no resultado: {len(df)}",
        f"Colunas disponíveis: {', '.join(columns)}",
    ]
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    cat_cols = [c for c in columns if c in df.columns and c not in numeric_cols]

    for c in cat_cols[:4]:
        top = df[c].value_counts().head(5)
        vals = ", ".join(f"{_fmt(v)} ({int(n)})" for v, n in top.items())
        lines.append(f"Valores mais frequentes de '{c}': {vals}")

    for c in numeric_cols[:4]:
        s = df[c].dropna()
        if len(s):
            lines.append(
                f"'{c}': média={s.mean():,.2f}, min={s.min():,.2f}, max={s.max():,.2f}, soma={s.sum():,.2f}"
            )

    return "\n".join(lines)


def compute_statistical_summary(data: list[dict]) -> str:
    """Compute aggregate statistical summary over numerical fields in result data."""
    if not data:
        return "Sem dados estatísticos disponíveis."
    try:
        df = pd.DataFrame(data)
        num_cols = df.select_dtypes(include=[np.number]).columns
        if num_cols.empty:
            return f"Total de registos retornados: {len(df)}."

        stats = []
        for col in num_cols[:4]:
            col_series = df[col].dropna()
            if not col_series.empty:
                s_min = col_series.min()
                s_max = col_series.max()
                s_mean = col_series.mean()
                s_sum = col_series.sum()
                stats.append(f"• {col}: soma={s_sum:,.2f}, média={s_mean:,.2f}, min={s_min:,.2f}, max={s_max:,.2f}")

        return "\n".join(stats)
    except Exception:
        return f"Total de registos analisados: {len(data)}."


def _fmt(value):
    """Format a value for display inside an insight table."""
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return "-"
    if isinstance(value, (float, np.floating)):
        return round(float(value), 2)
    if isinstance(value, (int, np.integer)):
        return int(value)
    return str(value)


def build_descriptive_table(data: list[dict], columns: list[str] | None = None) -> dict | None:
    """Build a descriptive statistics table (contagem, únicos, frequência, média, desvio, mínimo, quartis, máximo).

    Layout mirrors pandas ``describe``: rows are the metrics and columns are the
    dataset columns, so it renders as a compact, readable table.

    If the result data is already a describe()-style table (first column named
    "Estatística"), it is returned as-is instead of re-computing statistics.
    """
    if not data:
        return None
    try:
        df = pd.DataFrame(data)
    except Exception:
        return None
    if df.empty:
        return None

    cols = [c for c in (columns or list(df.columns)) if c in df.columns]
    first_col = cols[0].lower() if cols else ""

    # Already a descriptive table (e.g. from DataAnalysisAgent fallback) → present directly
    if first_col in ("estatística", "estatistica", "index"):
        return {
            "type": "table",
            "title": "Estatísticas Descritivas",
            "text": "Análise descritiva das colunas do resultado: contagem, média, desvio padrão, mínimo, quartis e máximo.",
            "columns": cols,
            "rows": df.head(20).astype(str).values.tolist(),
            "chart_data": None,
        }

    cols = cols[:6]

    numeric_cols = set(df.select_dtypes(include=[np.number]).columns)

    # Per-column metric values
    col_values: dict[str, dict[str, str | float | int]] = {}
    for col in cols:
        s = df[col]
        values: dict[str, str | float | int] = {
            "Contagem": int(s.count()),
            "Valores Únicos": int(s.nunique()),
        }
        # Frequência: most frequent value (or '-' when too many distinct values)
        if s.nunique() <= 20 and len(s) > 0:
            top = s.value_counts()
            values["Frequência"] = f"{_fmt(top.index[0])} ({int(top.iloc[0])})"
        else:
            values["Frequência"] = "-"

        if col in numeric_cols:
            for metric, fn in _NUMERIC_STATS_IDX.items():
                values[metric] = _fmt(fn(s.dropna()))
        else:
            for metric in _NUMERIC_STATS_IDX:
                values[metric] = "-"
        col_values[col] = values

    rows = []
    for metric in DESCRIPTIVE_METRICS:
        row = [metric] + [col_values[c].get(metric, "-") for c in cols]
        rows.append(row)

    return {
        "type": "table",
        "title": "Estatísticas Descritivas",
        "text": "Análise descritiva das colunas do resultado: contagem, valores únicos, frequência, média, desvio padrão, mínimo, quartis e máximo.",
        "columns": ["Métrica"] + cols,
        "rows": rows,
        "chart_data": None,
    }


def build_insight_chart(data: list[dict], columns: list[str] | None = None) -> dict | None:
    """Build chart_data from the analysis result when it is a natural aggregation.

    Returns None when the data is not chartable (empty, pure describe output, etc.).
    """
    if not data:
        return None
    try:
        df = pd.DataFrame(data)
    except Exception:
        return None
    if df.empty or len(df) > 50:
        return None

    cols = [c for c in (columns or list(df.columns)) if c in df.columns]
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()

    # Label column: first non-numeric column that is not the describe() label
    label_col = None
    for c in cols:
        if c in numeric_cols:
            continue
        if str(c).lower() in ("estatística", "estatistica", "index"):
            continue
        label_col = c
        break
    if label_col is None and cols:
        label_col = cols[0]

    value_col = numeric_cols[0] if numeric_cols else None
    if label_col is None or value_col is None:
        return None

    # Versão atual: apenas gráfico de barras. Linha/pizza ficam para versões futuras.
    chart_type = "bar_chart"

    chart_df = df.head(50)
    if chart_df[label_col].duplicated().any():
        chart_df = chart_df.groupby(label_col, as_index=False)[value_col].sum()

    chart_data = {
        "type": chart_type,
        "xKey": label_col,
        "yKey": value_col,
        "yKeys": [value_col],
        "data": chart_df.to_dict("records"),
        "title": f"Distribuição por {label_col}",
    }
    return {
        "type": "chart",
        "title": f"Visualização por {label_col}",
        "text": "Distribuição automática do principal indicador numérico.",
        "columns": None,
        "rows": None,
        "chart_data": chart_data,
    }


class InsightAgent:
    """Generate structured automatic insights (text, table, chart or combinations)."""

    def __init__(self, model_name: str | None = None):
        settings = get_settings()

        if not model_name:
            try:
                db = SessionLocal()
                try:
                    cfg = get_agent_model_config(db, "InsightAgent")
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
            temperature=0.3,
            max_tokens=400,
        )

    def run(
        self,
        question: str,
        analysis_result: dict,
        viz_result: dict,
        asked_questions: list[str] | None = None,
    ) -> list[dict]:
        """Return a list of structured insight blocks.

        Each block is a dict with optional keys:
        {
          "type": "text" | "table" | "chart" | "questions",
          "title": str,
          "text": str,
          "columns": list[str],
          "rows": list[list],
          "chart_data": dict,
          "questions": list[str]
        }

        ``asked_questions`` are prior user questions in the same session, used to
        avoid repeating follow-ups already asked.
        """
        data = analysis_result.get("data", []) or []
        columns = analysis_result.get("columns", []) or []
        summary = viz_result.get("content", "") or analysis_result.get("summary_text", "")

        blocks: list[dict] = []

        # 1. Descriptive statistics table (always reliable, computed locally)
        table_block = build_descriptive_table(data, columns)
        if table_block:
            blocks.append(table_block)

        # 2. Automatic chart when the result is a natural aggregation
        chart_block = build_insight_chart(data, columns)
        if chart_block:
            blocks.append(chart_block)

        # 3. LLM text observations + follow-up questions (new every response)
        text_insights, questions = self._llm_synthesis(
            question, data, columns, summary, asked_questions
        )
        for ins in text_insights:
            blocks.append({
                "type": "text",
                "title": "Observação",
                "text": ins,
                "columns": None,
                "rows": None,
                "chart_data": None,
            })

        # 4. Follow-up questions block (max 5) to keep the conversation flowing
        if questions:
            blocks.append({
                "type": "questions",
                "title": "Perguntas Sugeridas",
                "text": None,
                "columns": None,
                "rows": None,
                "chart_data": None,
                "questions": questions[:5],
            })

        return blocks

    @staticmethod
    def _dedupe_questions(original: str, questions: list[str], asked: list[str]) -> list[str]:
        """Return questions that don't repeat the original nor previously asked ones (case- and accent-insensitive)."""
        def norm(s: str) -> str:
            import unicodedata
            s = unicodedata.normalize("NFKD", str(s))
            s = "".join(c for c in s if not unicodedata.combining(c))
            return " ".join(s.lower().strip().split())

        seen = {norm(original)} if original else set()
        seen |= {norm(q) for q in (asked or [])}
        result: list[str] = []
        for q in questions:
            nq = norm(q)
            if nq and nq not in seen:
                seen.add(nq)
                result.append(q)
            if len(result) >= 5:
                break
        return result

    def _llm_synthesis(
        self,
        question: str,
        data: list[dict],
        columns: list[str],
        summary: str,
        asked_questions: list[str] | None = None,
    ) -> tuple[list[str], list[str]]:
        """Generate 2-3 observations plus up to 5 fresh follow-up questions via the LLM."""
        data_preview = json.dumps(data[:10], ensure_ascii=False, default=str)
        stats_summary = compute_statistical_summary(data)
        data_context = _build_data_context(data, columns)

        system = (
            "Você é um analista de dados sénior. "
            "Com base no sumário da análise, no contexto dos dados reais e na amostra fornecidos, "
            "responda APENAS com um objeto JSON válido, "
            "sem markdown e sem formatação adicional, com exatamente esta estrutura:\n"
            '{"observations": [...2 a 3 observações de negócio curtas e acionáveis em português...], '
            '"questions": [...até 5 perguntas de seguimento em português...]}\n'
            "As perguntas devem ser novas, variadas e fundamentadas nas colunas e nos valores reais dos dados "
            "(ex.: segmentar pelos valores mais frequentes de colunas categóricas, explorar intervalos ou extremos "
            "de colunas numéricas, comparar grupos, analisar tendências ou correlações). "
            "Nunca repita a pergunta original nem as perguntas já feitas."
        )
        human = (
            f"Pergunta original: {question}\n"
            f"Perguntas já feitas na conversa (evite repetir): {json.dumps(asked_questions or [], ensure_ascii=False)}\n"
            f"Sumário da Análise: {summary}\n"
            f"Contexto dos dados reais:\n{data_context}\n"
            f"Sumário Estatístico Global:\n{stats_summary}\n"
            f"Amostra de dados (primeiras 10 linhas): {data_preview}"
        )

        try:
            response = self.llm.invoke([SystemMessage(content=system), HumanMessage(content=human)])
            raw = response.content.strip()
            if raw.startswith("```"):
                raw = raw.split("```")[1]
                if raw.startswith("json"):
                    raw = raw[4:]
            parsed = json.loads(raw)

            if isinstance(parsed, dict):
                observations = [str(o) for o in (parsed.get("observations") or [])[:3]]
                questions = [str(q) for q in (parsed.get("questions") or [])[:5]]
                questions = self._dedupe_questions(question, questions, asked_questions or [])
                return observations, questions
            if isinstance(parsed, list):
                return [str(i) for i in parsed[:3]], []
        except Exception:
            pass

        # Fallback: deterministic observations + questions derived from the data
        observations = []
        if data:
            observations.append(f"Foram analisados {len(data)} registos no dataset.")
            if summary:
                observations.append(summary)
        return observations[:2], self._fallback_questions(data, columns, asked_questions)

    def _fallback_questions(
        self,
        data: list[dict],
        columns: list[str],
        asked_questions: list[str] | None = None,
    ) -> list[str]:
        """Deterministic follow-up questions grounded in real columns and frequent values."""
        if not data:
            return []
        try:
            df = pd.DataFrame(data)
        except Exception:
            return []
        if df.empty:
            return []

        numeric = df.select_dtypes(include=[np.number]).columns.tolist()
        categorical = [c for c in columns if c in df.columns and c not in numeric]

        qs: list[str] = []
        if categorical and numeric:
            c = categorical[0]
            n = numeric[0]
            top = df[c].value_counts().head(1)
            if len(top):
                top_val = _fmt(top.index[0])
                qs.append(f"Qual o desempenho de {n} para {c} = {top_val}?")
            else:
                qs.append(f"Como se distribui {n} por {c}?")
        if numeric:
            n = numeric[0]
            qs.append(f"Quais os valores mais extremos de {n}?")
        if len(numeric) >= 2:
            qs.append(f"Qual a relação entre {numeric[0]} e {numeric[1]}?")
        if len(categorical) >= 2:
            qs.append(f"Compare {categorical[0]} e {categorical[1]}")
        if not qs:
            qs = ["Apresente uma visão geral dos dados", "Quais são as principais estatísticas do dataset?"]
        return self._dedupe_questions("", qs, asked_questions or [])[:5]
