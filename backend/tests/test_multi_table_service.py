"""Automated tests for the multi-table relation detection and smart JOIN service.

Run with:
    python -m pytest tests/test_multi_table_service.py
(or from backend dir: .\\venv\\Scripts\\python.exe -m pytest tests/)
"""
import sys
from pathlib import Path

import pandas as pd
import pytest

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.services.multi_table_service import detect_relations, smart_join


def _write_csv(tmp_path: Path, name: str, rows: list[dict]) -> Path:
    df = pd.DataFrame(rows)
    path = tmp_path / name
    df.to_csv(path, index=False)
    return path


@pytest.fixture
def relational_dataset(tmp_path):
    """Create sales + customers + products CSVs with relational keys."""
    _write_csv(tmp_path, "clientes.csv", [
        {"id": 1, "nome": "Ana"},
        {"id": 2, "nome": "Bruno"},
        {"id": 3, "nome": "Carla"},
    ])
    _write_csv(tmp_path, "produtos.csv", [
        {"id": 10, "nome": "Mouse", "preco": 25.0},
        {"id": 11, "nome": "Teclado", "preco": 50.0},
        {"id": 12, "nome": "Monitor", "preco": 300.0},
    ])
    _write_csv(tmp_path, "vendas.csv", [
        {"id": 1, "cliente_id": 1, "produto_id": 10, "valor": 25.0},
        {"id": 2, "cliente_id": 1, "produto_id": 11, "valor": 50.0},
        {"id": 3, "cliente_id": 2, "produto_id": 12, "valor": 300.0},
    ])
    return tmp_path


@pytest.fixture
def unrelated_dataset(tmp_path):
    """Two CSVs with no shared keys."""
    _write_csv(tmp_path, "temperaturas.csv", [
        {"dia": 1, "temp": 20},
        {"dia": 2, "temp": 22},
    ])
    _write_csv(tmp_path, "vendas.csv", [
        {"venda_id": 1, "total": 10},
        {"venda_id": 2, "total": 30},
    ])
    return tmp_path


# ─── detect_relations ─────────────────────────────────────────────────────────


def test_detect_relations_detects_foreign_keys(relational_dataset):
    csv_files = ["vendas.csv", "clientes.csv", "produtos.csv"]
    relations = detect_relations(csv_files, relational_dataset)

    assert len(relations) >= 2

    # vendas.cliente_id → clientes.id
    cliente_rel = next(
        (r for r in relations if r["left_table"] == "vendas.csv" and r["left_key"] == "cliente_id"),
        None,
    )
    assert cliente_rel is not None
    assert cliente_rel["right_table"] == "clientes.csv"
    assert cliente_rel["right_key"] == "id"
    assert cliente_rel["confidence"] == "high"
    assert cliente_rel["match_type"] == "foreign_key_naming"

    # vendas.produto_id → produtos.id
    produto_rel = next(
        (r for r in relations if r["left_table"] == "vendas.csv" and r["left_key"] == "produto_id"),
        None,
    )
    assert produto_rel is not None
    assert produto_rel["right_table"] == "produtos.csv"
    assert produto_rel["right_key"] == "id"


def test_detect_relations_returns_empty_for_single_table(tmp_path):
    _write_csv(tmp_path, "clientes.csv", [{"id": 1, "nome": "Ana"}])
    assert detect_relations(["clientes.csv"], tmp_path) == []


def test_detect_relations_returns_empty_for_unrelated(unrelated_dataset):
    csv_files = ["temperaturas.csv", "vendas.csv"]
    assert detect_relations(csv_files, unrelated_dataset) == []


def test_detect_relations_exact_shared_column(tmp_path):
    _write_csv(tmp_path, "a.csv", [{"codigo": "X1", "v": 1}, {"codigo": "X2", "v": 2}])
    _write_csv(tmp_path, "b.csv", [{"codigo": "X1", "w": 9}, {"codigo": "X2", "w": 8}])

    relations = detect_relations(["a.csv", "b.csv"], tmp_path)
    assert any(r["left_table"] == "a.csv" and r["left_key"] == "codigo" for r in relations)
    assert any(r["right_table"] == "b.csv" and r["right_key"] == "codigo" for r in relations)


# ─── smart_join ───────────────────────────────────────────────────────────────


def test_smart_join_merges_fact_with_dimensions(relational_dataset):
    csv_files = ["vendas.csv", "clientes.csv", "produtos.csv"]
    relations = detect_relations(csv_files, relational_dataset)

    df, log = smart_join(csv_files, relational_dataset, relations)

    # Root is the fact table (vendas) — 3 rows preserved
    assert len(df) == 3

    # Joined columns from dimensions present
    assert "nome" in df.columns  # from clientes
    assert "preco" in df.columns  # from produtos

    # Join log describes the joins
    joined_text = " ".join(log)
    assert "clientes" in joined_text
    assert "produtos" in joined_text


def test_smart_join_fallback_concat_when_no_relations(unrelated_dataset):
    csv_files = ["temperaturas.csv", "vendas.csv"]
    df, log = smart_join(csv_files, unrelated_dataset, [])

    assert len(df) == 4  # 2 + 2 concatenated
    assert any("concatenados" in line for line in log)


def test_smart_join_single_table_concat(tmp_path):
    _write_csv(tmp_path, "clientes.csv", [{"id": 1, "nome": "Ana"}])
    df, log = smart_join(["clientes.csv"], tmp_path, [])

    assert len(df) == 1
    assert any("concatenados" in line for line in log)


def test_smart_join_data_correctness(relational_dataset):
    """Verify the join actually produces correct cross-table data."""
    csv_files = ["vendas.csv", "clientes.csv", "produtos.csv"]
    relations = detect_relations(csv_files, relational_dataset)
    df, _ = smart_join(csv_files, relational_dataset, relations)

    # Row where cliente_id == 2 → nome should be Bruno
    row = df[df["cliente_id"] == 2].iloc[0]
    assert row["nome"] == "Bruno"
    assert row["preco"] == 300.0
