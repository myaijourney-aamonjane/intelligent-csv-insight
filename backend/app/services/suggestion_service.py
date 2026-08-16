"""Suggestion service – generates suggested questions based on dataset metadata AND actual data values."""
from __future__ import annotations

import random
import unicodedata


_DATETIME_NAME_TOKENS = ("date", "data", "created", "updated", "time", "mês", "mes", "ano", "periodo", "fecha", "datetime")


def _norm_question(s: str) -> str:
    """Normalize a question for fuzzy comparison (lowercase, no accents, collapsed spaces)."""
    s = unicodedata.normalize("NFKD", str(s))
    s = "".join(c for c in s if not unicodedata.combining(c))
    return " ".join(s.lower().strip().split())


def _col_type(columns: list[dict], name: str) -> str:
    for col in columns:
        if col.get("name") == name:
            return str(col.get("semantic_type") or "")
    return ""


def _is_datetime_like(name: str) -> bool:
    c = name.lower()
    return any(k in c for k in _DATETIME_NAME_TOKENS)


def _top_values(columns: list[dict], name: str, limit: int = 5) -> list[str]:
    """Return the most frequent values of a column (real data values)."""
    for col in columns:
        if col.get("name") == name:
            vals = col.get("top_values") or []
            return [str(v) for v in vals[:limit]]
    return []


def _build_question_pool(metadata: dict) -> list[str]:
    """Build a large pool of distinct suggested questions (structure + data-driven)."""
    columns = (metadata or {}).get("columns", []) or []
    if not columns:
        return []

    identifiers = {
        c["name"] for c in columns
        if _col_type(columns, c["name"]) == "identifier"
    }

    numeric = [
        c["name"] for c in columns
        if _col_type(columns, c["name"]) == "numeric_continuous"
        or "int" in str(c.get("dtype")) or "float" in str(c.get("dtype"))
    ]

    datetime_cols = [
        c["name"] for c in columns
        if _col_type(columns, c["name"]) == "datetime" or _is_datetime_like(c["name"])
    ]

    categorical = [
        c["name"] for c in columns
        if _col_type(columns, c["name"]) == "categorical"
    ]
    if not categorical:
        categorical = [
            c["name"] for c in columns
            if c["name"] not in numeric and c["name"] not in datetime_cols and c["name"] not in identifiers
        ]

    pool: list[str] = []

    # ── Structure-based questions (column types & names) ─────────────────────
    for m in numeric[:2]:
        if categorical:
            for c in categorical[:2]:
                pool.append(f"Qual o total de {m} por {c}?")
                pool.append(f"Top {c} por {m}")
                pool.append(f"Qual a média de {m} por {c}?")
        else:
            pool.append(f"Qual o valor total de {m}?")
            pool.append(f"Quais as estatísticas descritivas de {m}?")

    for c in categorical[:3]:
        pool.append(f"Como se distribuem os dados por {c}?")
        pool.append(f"Quais são os valores mais frequentes de {c}?")
        pool.append(f"Quantos valores únicos tem {c}?")

    if len(categorical) >= 2:
        pool.append(f"Compare a relação entre {categorical[0]} e {categorical[1]}")

    if datetime_cols:
        time_col = datetime_cols[0]
        if numeric:
            pool.append(f"Como evoluiu {numeric[0]} ao longo do tempo?")
            pool.append(f"Qual o período com maior {numeric[0]}?")
        else:
            pool.append("Quantos registos existem por período de tempo?")

    # ── Data-driven questions (real values from the data) ────────────────────
    for c in categorical[:3]:
        tops = _top_values(columns, c, limit=4)
        if not tops:
            continue
        for top in tops[:2]:
            if numeric:
                pool.append(f"Qual o total de {numeric[0]} quando {c} é '{top}'?")
                pool.append(f"Qual a média de {numeric[0]} para {c} '{top}'?")
            pool.append(f"Quantos registos existem para {c} '{top}'?")
        if len(tops) >= 2 and numeric:
            pool.append(f"Compare {numeric[0]} entre {c} '{tops[0]}' e '{tops[1]}'")
            pool.append(f"Qual tem mais registos: {c} '{tops[0]}' ou '{tops[1]}'?")

    if len(numeric) >= 2:
        pool.append(f"Qual é a correlação entre {numeric[0]} e {numeric[1]}?")

    if numeric:
        pool.append(f"Quais os valores mais extremos de {numeric[0]}?")
        pool.append(f"Qual o valor máximo de {numeric[0]}?")

    # Dedupe preserving first occurrence
    seen: set[str] = set()
    unique: list[str] = []
    for q in pool:
        if q not in seen:
            seen.add(q)
            unique.append(q)
    return unique


def generate_suggested_questions(
    metadata: dict,
    dataset_name: str = "",
    refresh: int = 0,
    asked_questions: list[str] | None = None,
) -> list[str]:
    """
    Build dataset-aware suggested questions from column metadata and real data values.

    Two kinds of questions are produced:
      * Structure-based — column types, names, datetime/numeric/categorical relations.
      * Data-driven — questions that reference real values present in the data
        (e.g. filters like "vendas quando Cidade é 'Lisboa'"), not just the schema.

    `refresh` rotates a sliding window over the question pool, so every click on
    "atualizar" clears the previous set and returns a genuinely different one.

    `asked_questions` are questions already asked in the current session; any
    suggestion that matches one of them (case- and accent-insensitive) is dropped.
    """
    rng = random.Random(refresh)
    general = "Faça uma análise geral dos dados"

    asked_set = {_norm_question(q) for q in (asked_questions or [])}

    pool = _build_question_pool(metadata)
    if not pool:
        fallback = [
            general,
            "Quais são as principais estatísticas do dataset?",
            "Apresente uma visão geral das colunas e dos tipos de dados",
            "Qual é a tendência principal nos dados?",
            "Identifique os valores mais altos e mais baixos",
        ]
        return _drop_asked(fallback, asked_set, general)

    # How many data questions to show (5 + the general one)
    n = 5
    window = max(n, min(len(pool), 12))

    # Rotate the start of the window deterministically per refresh
    start = (refresh * 3) % max(1, len(pool))

    # Deterministic shuffle (seeded) so each refresh permutes the pool too
    shuffled = pool[:]
    rng.shuffle(shuffled)

    # Build the rotated window: take `window` items starting at `start`
    if len(shuffled) <= window:
        selected = shuffled
    else:
        selected = shuffled[start:] + shuffled[:start]
        selected = selected[:window]

    # Vary the selection index with refresh to surface different questions
    out = selected[:n]
    out.append(general)
    return _drop_asked(out, asked_set, general)


def _drop_asked(questions: list[str], asked_set: set[str], general: str) -> list[str]:
    """Remove suggestions already asked, guaranteeing at least one fallback remains."""
    kept = [q for q in questions if _norm_question(q) not in asked_set]
    if not kept:
        kept = [q for q in (general, "Quais são as principais estatísticas do dataset?") if _norm_question(q) not in asked_set]
    if not kept:
        kept = [general]
    return kept[:6]
