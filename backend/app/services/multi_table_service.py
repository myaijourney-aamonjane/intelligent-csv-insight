"""Multi-Table Service – automatic relational key detection and smart JOIN between multiple CSV tables."""
from __future__ import annotations

import csv
from pathlib import Path
from typing import NamedTuple

import pandas as pd


class Relation(NamedTuple):
    left_table: str
    left_key: str
    right_table: str
    right_key: str
    confidence: str   # "high" | "medium" | "low"


def _sniff_delimiter(sample: bytes) -> str:
    """Detect the field delimiter from a CSV byte sample (supports `;`, `,`, tab, `|`)."""
    text = None
    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            text = sample.decode(encoding)
            break
        except Exception:
            continue
    if text is None:
        text = sample.decode("latin-1", errors="replace")
    try:
        dialect = csv.Sniffer().sniff(text[:4096], delimiters=",;\t|")
        return dialect.delimiter
    except Exception:
        return ","


def _infer_decimal(sep: str, sample: bytes) -> str:
    """Infer the decimal separator from the delimiter and a byte sample.

    European/Portuguese CSVs typically use `;` (or `|`, tab) as field delimiter
    and `,` as decimal separator (e.g. ``4603,42``). Standard US/UTF files use
    `,` for fields and `.` for decimals. When ambiguous, sample a numeric-looking
    field and count which decimal marker appears in it.
    """
    if sep == ",":
        return "."
    if sep in (";", "|", "\t"):
        # Confirm with a sample: prefer ',' decimal unless the sample clearly uses '.'.
        text = sample.decode("latin-1", errors="replace")[:8192]
        for line in text.splitlines()[:20]:
            cells = line.split(sep)
            for cell in cells:
                c = cell.strip()
                if c and c[0].isdigit() and ("," in c or "." in c):
                    return "," if "," in c else "."
        return ","
    return "."


def read_csv_safe(path: Path, **kwargs) -> pd.DataFrame:
    """Read a CSV file tolerating common encodings, delimiters and decimal formats."""
    sep = kwargs.pop("sep", None)
    decimal = kwargs.pop("decimal", None)
    if sep is None:
        with open(path, "rb") as f:
            sample = f.read(8192)
        sep = _sniff_delimiter(sample)
    else:
        with open(path, "rb") as f:
            sample = f.read(8192)
    if decimal is None:
        decimal = _infer_decimal(sep, sample)
    last_exc: Exception | None = None
    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            return pd.read_csv(path, encoding=encoding, sep=sep, decimal=decimal, **kwargs)
        except Exception as exc:
            last_exc = exc
    raise last_exc


def _load_dfs(csv_files: list[str], base_dir: Path) -> dict[str, pd.DataFrame]:
    """Load each CSV file into a dict keyed by filename."""
    dfs: dict[str, pd.DataFrame] = {}
    for csv_name in csv_files:
        path = _find(base_dir, csv_name)
        if path:
            try:
                dfs[csv_name] = read_csv_safe(path, nrows=5000)
            except Exception:
                pass
    return dfs


def _find(base: Path, name: str) -> Path | None:
    p = base / name
    if p.exists():
        return p
    found = list(base.rglob(name))
    return found[0] if found else None


def _is_id_col(col_name: str) -> bool:
    """Return True if column name looks like a key/identifier column."""
    lower = col_name.lower()
    return (
        lower == "id"
        or lower.endswith("_id")
        or lower.endswith("_code")
        or lower.endswith("_codigo")
        or lower.endswith("_key")
        or lower in ("codigo", "code", "nif", "cpf", "cnpj", "uuid")
    )


def detect_relations(csv_files: list[str], base_dir: Path) -> list[dict]:
    """
    Detect relational key pairs among multiple CSV files.

    Strategy:
    1. Exact column name match: if table A has column X and table B also has column X,
       and X looks like a key column OR both share high value overlap → candidate relation.
    2. Foreign key naming: if table A has `cliente_id` and table B has `id` (and B's
       table name contains "clientes") → strong relation.

    Returns a list of relation dicts with fields:
        left_table, left_key, right_table, right_key, confidence, match_type
    """
    if len(csv_files) < 2:
        return []

    dfs = _load_dfs(csv_files, base_dir)
    if len(dfs) < 2:
        return []

    relations: list[dict] = []
    table_names = list(dfs.keys())

    for i, left_name in enumerate(table_names):
        left_df = dfs[left_name]
        left_stem = Path(left_name).stem.lower()

        for right_name in table_names[i + 1:]:
            right_df = dfs[right_name]
            right_stem = Path(right_name).stem.lower()

            # --- Strategy 1: Exact column name match ---
            shared_cols = set(left_df.columns) & set(right_df.columns)
            for col in shared_cols:
                if col.lower() in ("id", "uuid"):
                    # Generic primary-key names appear in almost every table and are
                    # NOT reliable join keys on their own. They are handled correctly
                    # by Strategy 2 (foreign key naming, e.g. cliente_id → id).
                    continue
                if _is_id_col(col):
                    confidence = "high"
                else:
                    # Check value overlap
                    left_vals = set(left_df[col].dropna().astype(str).unique())
                    right_vals = set(right_df[col].dropna().astype(str).unique())
                    if not left_vals or not right_vals:
                        continue
                    overlap = len(left_vals & right_vals) / min(len(left_vals), len(right_vals))
                    if overlap >= 0.7:
                        confidence = "high"
                    elif overlap >= 0.3:
                        confidence = "medium"
                    else:
                        continue

                relations.append({
                    "left_table": left_name,
                    "left_key": col,
                    "right_table": right_name,
                    "right_key": col,
                    "confidence": confidence,
                    "match_type": "exact_shared_column",
                })

            # --- Strategy 2: Foreign key naming (left.X_id → right.id) ---
            for left_col in left_df.columns:
                left_lower = left_col.lower()
                if not left_lower.endswith("_id"):
                    continue
                # Derive candidate table stem from the prefix before _id
                prefix = left_lower.replace("_id", "")
                # Try singular/plural forms
                if right_stem.startswith(prefix) or prefix.startswith(right_stem):
                    # Find the id column in the right table
                    right_id_candidates = [c for c in right_df.columns if c.lower() == "id"]
                    if right_id_candidates:
                        right_col = right_id_candidates[0]
                        # Avoid duplicate entry
                        already = any(
                            r["left_table"] == left_name and r["left_key"] == left_col
                            and r["right_table"] == right_name and r["right_key"] == right_col
                            for r in relations
                        )
                        if not already:
                            relations.append({
                                "left_table": left_name,
                                "left_key": left_col,
                                "right_table": right_name,
                                "right_key": right_col,
                                "confidence": "high",
                                "match_type": "foreign_key_naming",
                            })

    return relations


def smart_join(csv_files: list[str], base_dir: Path, relations: list[dict]) -> tuple[pd.DataFrame, list[str]]:
    """
    Execute a chain of LEFT JOINs using detected relations.

    Returns:
        (joined_df, join_log) where join_log is a list of human-readable strings
        describing each join performed.
    """
    dfs = _load_dfs(csv_files, base_dir)
    if not dfs:
        return pd.DataFrame(), []

    if not relations or len(dfs) == 1:
        # Fallback: simple concat (original behaviour)
        combined = pd.concat(list(dfs.values()), ignore_index=True)
        return combined, ["Nenhuma relação detetada — dados concatenados."]

    # Pick the largest table as the root (fact table heuristic)
    root_name = max(dfs, key=lambda k: len(dfs[k]))
    result_df = dfs[root_name].copy()
    join_log: list[str] = [f"Tabela raiz (facto): **{root_name}** ({len(result_df):,} linhas)"]
    joined_tables = {root_name}

    # Greedily apply relations that can extend the joined set
    remaining = list(relations)
    max_iterations = len(relations) + 1

    for _ in range(max_iterations):
        if not remaining:
            break
        applied_any = False
        still_remaining = []

        for rel in remaining:
            left, lk, right, rk = rel["left_table"], rel["left_key"], rel["right_table"], rel["right_key"]

            # Can join if one side is already in the result
            if left in joined_tables and right not in joined_tables and right in dfs:
                suffix = f"_{Path(right).stem}"
                result_df = result_df.merge(
                    dfs[right],
                    left_on=lk,
                    right_on=rk,
                    how="left",
                    suffixes=("", suffix),
                )
                joined_tables.add(right)
                join_log.append(
                    f"JOIN: **{left}**.`{lk}` → **{right}**.`{rk}` "
                    f"[{rel['confidence'].upper()} — {rel['match_type']}]"
                )
                applied_any = True

            elif right in joined_tables and left not in joined_tables and left in dfs:
                suffix = f"_{Path(left).stem}"
                result_df = result_df.merge(
                    dfs[left],
                    left_on=rk,
                    right_on=lk,
                    how="left",
                    suffixes=("", suffix),
                )
                joined_tables.add(left)
                join_log.append(
                    f"JOIN: **{right}**.`{rk}` → **{left}**.`{lk}` "
                    f"[{rel['confidence'].upper()} — {rel['match_type']}]"
                )
                applied_any = True

            else:
                still_remaining.append(rel)

        remaining = still_remaining
        if not applied_any:
            break

    # Append any tables that couldn't be joined via relations (concat fallback)
    unjoined = set(dfs.keys()) - joined_tables
    for table_name in unjoined:
        result_df = pd.concat([result_df, dfs[table_name]], ignore_index=True)
        join_log.append(f"CONCAT (sem relação detetada): **{table_name}**")

    return result_df, join_log
