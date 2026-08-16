"""Data Understanding Agent – reads or synthesizes the Data Dictionary and builds rich column metadata."""
from __future__ import annotations

import json
import re
from pathlib import Path
import pandas as pd

from app.agents.dictionary_generator_agent import DictionaryGeneratorAgent
from app.services.multi_table_service import detect_relations, read_csv_safe


def infer_semantic_type(col_name: str, dtype_str: str, sample_series: pd.Series) -> str:
    """Infer semantic column type (datetime, numeric_continuous, categorical, identifier, text)."""
    c_lower = col_name.lower()

    if any(k in c_lower for k in ("id", "code", "codigo", "código", "uuid", "guid", "cpf", "cnpj", "nif")):
        return "identifier"

    if "int" in dtype_str or "float" in dtype_str:
        if sample_series.nunique() <= 10 and len(sample_series) > 20:
            return "categorical"
        return "numeric_continuous"

    if "date" in dtype_str or "time" in dtype_str or any(k in c_lower for k in ("date", "data", "created", "updated", "time", "mês", "ano")):
        return "datetime"

    n_unique = sample_series.nunique()
    if n_unique <= 50:
        return "categorical"

    return "text_unstructured"


class DataUnderstandingAgent:
    """Interpret or generate the Data Dictionary to build rich column metadata."""

    def run(self, csv_files: list[str], dict_file: str | None, base_dir: Path) -> dict:
        """
        Returns metadata_json with structure:
        {
          "columns": [
            {
              "name": "col",
              "dtype": "string",
              "semantic_type": "categorical|numeric_continuous|datetime|identifier|text",
              "description": "...",
              "sample": [...],
              "top_values": [...]
            }
          ],
          "dict_content": "raw text"
        }
        """
        metadata = {"columns": [], "dict_content": ""}

        # Read all CSVs to get column types and samples
        all_dfs: list[pd.DataFrame] = []
        for csv_name in csv_files:
            csv_path = self._find_file(base_dir, csv_name)
            if csv_path:
                try:
                    df = read_csv_safe(csv_path, nrows=1000)
                    all_dfs.append(df)
                except Exception:
                    pass

        if all_dfs:
            combined = pd.concat(all_dfs, ignore_index=True)
            for col in combined.columns:
                series = combined[col].dropna()
                dtype_str = str(combined[col].dtype)
                samples = series.head(3).tolist()
                top_vals = series.value_counts().head(10).index.astype(str).tolist() if len(series) > 0 else []
                sem_type = infer_semantic_type(col, dtype_str, series)

                metadata["columns"].append({
                    "name": col,
                    "dtype": dtype_str,
                    "semantic_type": sem_type,
                    "description": "",
                    "sample": [str(s) for s in samples],
                    "top_values": top_vals,
                })

        # 1. Read original Data Dictionary text if available
        if dict_file:
            dict_path = self._find_file(base_dir, dict_file)
            if dict_path:
                try:
                    raw = dict_path.read_text(encoding="utf-8", errors="ignore")
                    metadata["dict_content"] = raw[:4000]
                    metadata["columns"] = self._enrich_from_dict(metadata["columns"], raw)
                except Exception:
                    pass

        # 2. Check if any columns still lack descriptions. If so, invoke DictionaryGeneratorAgent
        missing_descriptions = any(not c.get("description") for c in metadata["columns"])
        if missing_descriptions or not dict_file:
            try:
                dict_gen = DictionaryGeneratorAgent()
                generated_desc = dict_gen.run(metadata["columns"])

                synthetic_lines = ["# Dicionário de Dados Sintético (Gerado por IA)\n"]
                for c in metadata["columns"]:
                    col_name = c["name"]
                    if not c.get("description") and col_name in generated_desc:
                        c["description"] = generated_desc[col_name]
                    synthetic_lines.append(f"- **{col_name}** ({c.get('semantic_type', 'geral')}): {c.get('description', '')}")

                if not metadata["dict_content"]:
                    metadata["dict_content"] = "\n".join(synthetic_lines)
            except Exception:
                pass

        # Detect multi-table relations if there are multiple CSVs
        if len(csv_files) > 1:
            try:
                relations = detect_relations(csv_files, base_dir)
                metadata["relations"] = relations
                if relations:
                    rel_lines = [f"\n\n# Relações Detetadas entre Tabelas"]
                    for r in relations:
                        rel_lines.append(
                            f"- **{r['left_table']}**.`{r['left_key']}` → **{r['right_table']}**.`{r['right_key']}` "
                            f"[{r['confidence'].upper()}]"
                        )
                    metadata["dict_content"] += "\n".join(rel_lines)
            except Exception:
                metadata["relations"] = []
        else:
            metadata["relations"] = []

        return metadata

    def _find_file(self, base: Path, name: str) -> Path | None:
        p = base / name
        if p.exists():
            return p
        found = list(base.rglob(name))
        return found[0] if found else None

    def _enrich_from_dict(self, columns: list[dict], raw: str) -> list[dict]:
        """Naive enrichment: search for column names in the dictionary text."""
        for col in columns:
            pattern = re.compile(
                rf"(?i){re.escape(col['name'])}[\s:–-]+(.{{10,100}})",
            )
            m = pattern.search(raw)
            if m:
                col["description"] = m.group(1).strip()
        return columns
