"""Acceptance test for the intelligent query pipeline (text, table, bar, line, pie).

Runs real queries through `run_query_crew` against a purpose-built test dataset,
checks that each response contains the expected output artifact and computes an
acceptance index (target >= 80%). Writes a Markdown report to the project root.

Run from the backend dir:  .\\venv\\Scripts\\python.exe tests\\acceptance_queries.py
"""
from __future__ import annotations

import asyncio
import csv
import datetime as dt
import io
import json
import os
import sys
import traceback as tb
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent          # backend/
PROJECT_ROOT = BASE_DIR.parent                              # project root
UPLOADS_DIR = BASE_DIR / "uploads"
REPORT_PATH = PROJECT_ROOT / "relatorio_testes_aceitacao.md"

if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

DATASET_NAME = "aceitacao_vendas"
CSV_NAME = "aceitacao_vendas.csv"
TARGET_ACCEPTANCE = 0.80

REGIOS = ["Norte", "Sul", "Centro", "Leste"]
CATEGORIAS = ["Eletrónica", "Alimentar", "Vestuário", "Saúde"]


def _build_csv() -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["data", "regiao", "categoria", "unidades", "vendas"])
    for mes in range(1, 13):
        for ri, regiao in enumerate(REGIOS):
            for ci, categoria in enumerate(CATEGORIAS):
                writer.writerow([
                    f"2025-{mes:02d}-15",
                    regiao,
                    categoria,
                    20 + mes + ri,
                    1000 + mes * 100 + ri * 50 + ci * 25,
                ])
    return buf.getvalue().encode("utf-8")


def _metadata_json() -> str:
    return json.dumps({
        "columns": [
            {"name": "data", "dtype": "datetime", "description": "Data da venda", "sample": ["2025-01-15"]},
            {"name": "regiao", "dtype": "string", "description": "Região da venda", "sample": ["Norte"]},
            {"name": "categoria", "dtype": "string", "description": "Categoria do produto", "sample": ["Eletrónica"]},
            {"name": "unidades", "dtype": "number", "description": "Unidades vendidas", "sample": ["22"]},
            {"name": "vendas", "dtype": "number", "description": "Valor das vendas", "sample": ["1125"]},
        ],
        "relations": [],
    }, ensure_ascii=False)


def _seed_dataset():
    from app.database import SessionLocal
    from app.models import Dataset

    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    csv_path = UPLOADS_DIR / CSV_NAME
    if not csv_path.exists():
        csv_path.write_bytes(_build_csv())

    db = SessionLocal()
    try:
        existing = db.query(Dataset).filter(Dataset.name == DATASET_NAME).first()
        if existing:
            return existing
        content = csv_path.read_bytes()
        dataset = Dataset(
            name=DATASET_NAME,
            original_filename=f"{DATASET_NAME}.zip",
            storage_path=str(UPLOADS_DIR),
            row_count=len(REGIOS) * len(CATEGORIAS) * 12,
            col_count=5,
            file_size_bytes=len(content),
            csv_files=json.dumps([CSV_NAME]),
            metadata_json=_metadata_json(),
        )
        db.add(dataset)
        db.commit()
        db.refresh(dataset)
        return dataset
    finally:
        db.close()


def _insight_chart_types(insights: list) -> list[str]:
    types = []
    for block in insights or []:
        if not isinstance(block, dict):
            continue
        cd = block.get("chart_data")
        if isinstance(cd, dict) and cd.get("type"):
            types.append(cd["type"])
        if block.get("type") == "table" and block.get("columns") and block.get("rows"):
            types.append("table")
        if block.get("type") == "text" and block.get("text"):
            types.append("text")
        if block.get("type") == "questions":
            types.append("questions")
    return types


def _evaluate(case: dict, result: dict) -> dict:
    expected = case["expected"]
    response_type = result.get("response_type", "")
    content = result.get("content", "") or ""
    table_data = result.get("table_data")
    chart_data = result.get("chart_data")
    insights = result.get("insights", [])
    insight_kinds = _insight_chart_types(insights)

    passes = False
    details = []

    if expected == "text":
        passes = response_type in ("text", "kpi") or (
            bool(content) and ("text" in insight_kinds) and "table" not in insight_kinds
        )
        details.append(f"response_type={response_type!r}, len(content)={len(content)}")

    elif expected == "table":
        passes = (
            response_type == "table"
            or bool(table_data and table_data.get("columns") and table_data.get("rows"))
            or "table" in insight_kinds
        )
        details.append(f"response_type={response_type!r}, table_data={bool(table_data)}")

    else:  # bar_chart / line_chart / pie_chart
        expected_chart = expected
        actual_charts = []
        if isinstance(chart_data, dict) and chart_data.get("type"):
            actual_charts.append(chart_data["type"])
        actual_charts += [t for t in insight_kinds if t in ("bar_chart", "line_chart", "pie_chart")]
        passes = expected_chart in actual_charts
        details.append(
            f"response_type={response_type!r}, main_chart={chart_data.get('type') if isinstance(chart_data, dict) else None}, "
            f"insight_charts={[t for t in insight_kinds if 'chart' in str(t)]}"
        )

    return {"pass": passes, "details": "; ".join(details)}


def _model_name() -> str:
    try:
        from app.config import get_settings
        return get_settings().openrouter_model
    except Exception:
        return "desconhecido"


async def _run_all(dataset) -> list[dict]:
    from app.agents.crew import run_query_crew

    cases = [
        {"id": 1, "name": "Resposta em texto", "expected": "text",
         "question": "Escreve um texto com as principais conclusões sobre as vendas do dataset, sem tabelas nem gráficos."},
        {"id": 2, "name": "Tabela de dados", "expected": "table",
         "question": "Mostra todas as linhas do dataset de vendas."},
        {"id": 3, "name": "Gráfico de barras", "expected": "bar_chart",
         "question": "Mostra o total de vendas por região."},
        {"id": 4, "name": "Tendência temporal (bar nesta versão)", "expected": "bar_chart",
         "question": "Como evoluíram as vendas ao longo do tempo?"},
        {"id": 5, "name": "Partilha percentual (bar nesta versão)", "expected": "bar_chart",
         "question": "Qual a partilha percentual de vendas por categoria?"},
    ]

    results = []
    for case in cases:
        entry = {**case, "ok": False, "error": None, "response_type": None, "details": ""}
        try:
            result = await run_query_crew(case["question"], dataset)
            eval_result = _evaluate(case, result)
            entry["ok"] = eval_result["pass"]
            entry["response_type"] = result.get("response_type")
            entry["details"] = eval_result["details"]
        except Exception as exc:
            entry["error"] = f"{type(exc).__name__}: {exc}"
            entry["details"] = tb.format_exc(limit=3)
        results.append(entry)
        print(f"[{entry['id']}] {entry['name']}: {'PASS' if entry['ok'] else 'FAIL'}")

    return results


def _write_report(results: list[dict], acceptance: float, model: str) -> None:
    now = dt.datetime.now().strftime("%d/%m/%Y %H:%M")
    passed = sum(1 for r in results if r["ok"])
    total = len(results)
    ok = acceptance >= TARGET_ACCEPTANCE

    lines = []
    lines.append("# Relatório de Testes de Aceitação — Consultas Inteligentes")
    lines.append("")
    lines.append(f"**Data de execução:** {now}")
    lines.append("")
    lines.append("## 1. Índice de Aceitação")
    lines.append("")
    lines.append(f"- **Índice exigido:** {TARGET_ACCEPTANCE:.0%}")
    lines.append(f"- **Índice obtido:** {acceptance:.0%} ({passed}/{total} casos aprovados)")
    lines.append("")
    lines.append(f"- **Veredicto:** {'✅ ACEITE' if ok else '❌ REJEITADO'}")
    lines.append("")
    lines.append("## 2. Ambiente")
    lines.append("")
    lines.append(f"- Dataset de teste: `{DATASET_NAME}` (48 linhas, 5 colunas: data, regiao, categoria, unidades, vendas)")
    lines.append(f"- Modelo LLM configurado: `{model}`")
    lines.append(f"- Pipeline: QueryInterpretation → DataAnalysis → Visualization → Insight (`run_query_crew`)")
    lines.append("")
    lines.append("## 3. Critérios de Aceitação por Tipo de Saída")
    lines.append("")
    lines.append("| Tipo esperado | Critério de aceitação |")
    lines.append("|---|---|")
    lines.append("| `text` | `response_type` é `text`/`kpi` OU conteúdo não vazio com observação de texto (sem tabela) |")
    lines.append("| `table` | `response_type` é `table`, ou `table_data` preenchido, ou bloco de tabela nos insights |")
    lines.append("| `bar_chart` | gráfico `bar_chart` na resposta principal OU em qualquer insight |")
    lines.append("| `line_chart`/`pie_chart` | (desativados nesta versão — apenas `bar_chart`) |")
    lines.append("")
    lines.append("## 4. Resultados por Caso de Teste")
    lines.append("")
    lines.append("| # | Caso | Consulta | Tipo esperado | Tipo obtido | Resultado | Detalhes / Erro |")
    lines.append("|---|------|----------|---------------|-------------|-----------|------------------|")
    for r in results:
        lines.append(
            f"| {r['id']} | {r['name']} | `{r['question']}` | `{r['expected']}` | "
            f"`{r['response_type'] or '—'}` | {'✅ PASS' if r['ok'] else '❌ FAIL'} | "
            f"{r['details'].splitlines()[0][:160] if r['details'] else r['error'] or ''} |"
        )
    lines.append("")
    lines.append(f"**Total:** {passed}/{total} casos aprovados.")
    lines.append("")

    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nRelatório escrito em: {REPORT_PATH}")


async def main():
    print("A preparar dataset de teste...")
    dataset = _seed_dataset()
    model = _model_name()
    print(f"Dataset: {dataset.name} (id={dataset.id})")
    print("A executar consultas (pipeline real com LLM)...\n")
    results = await _run_all(dataset)
    passed = sum(1 for r in results if r["ok"])
    acceptance = passed / len(results)
    _write_report(results, acceptance, model)
    print(f"\nÍndice de aceitação: {acceptance:.0%} ({passed}/{len(results)})")
    return acceptance >= TARGET_ACCEPTANCE


if __name__ == "__main__":
    ok = asyncio.run(main())
    sys.exit(0 if ok else 1)
