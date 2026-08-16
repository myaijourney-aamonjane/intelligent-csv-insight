"""Upload Agent – validates and extracts ZIP, identifies CSVs and Data Dictionary."""
from __future__ import annotations

import io
import json
import os
import zipfile
import pandas as pd
from pathlib import Path


DICT_KEYWORDS = ("dict", "dictionary", "dicionario", "dicionário", "data_dict", "datadict")


def find_data_dictionary(names: list[str]) -> str | None:
    """Return the filename most likely to be the Data Dictionary."""
    for name in names:
        stem = Path(name).stem.lower()
        if any(kw in stem for kw in DICT_KEYWORDS):
            return name
    # Fallback: non-CSV text file
    for name in names:
        if Path(name).suffix.lower() in (".txt", ".md", ".json"):
            return name
    return None


def count_csv_rows_streaming(csv_path: Path) -> int:
    """Fast streaming line counter without loading full DataFrame in memory."""
    try:
        with open(csv_path, "rb") as f:
            lines = sum(1 for line in f if line.strip())
        return max(0, lines - 1)  # Excludes header row
    except Exception:
        return 0


class UploadAgent:
    """Validate ZIP, extract files, identify CSVs and Data Dictionary."""

    def run(
        self,
        contents: bytes,
        dest_dir: Path,
    ) -> dict:
        """
        Returns:
          {
            "csv_files": [...],
            "dict_file": "...",
            "row_count": int,
            "col_count": int,
            "has_data_dictionary": bool,
          }
        """
        dest_dir.mkdir(parents=True, exist_ok=True)

        if not zipfile.is_zipfile(io.BytesIO(contents)):
            raise ValueError("O ficheiro enviado não é um ZIP válido.")

        with zipfile.ZipFile(io.BytesIO(contents)) as zf:
            members = [
                m for m in zf.namelist()
                if not m.startswith("__MACOSX") and not m.endswith("/")
            ]
            zf.extractall(dest_dir)

        csv_files = [m for m in members if Path(m).suffix.lower() == ".csv"]
        if not csv_files:
            raise ValueError("Nenhum ficheiro CSV encontrado no ZIP.")

        # Preserve relative paths or basenames cleanly
        csv_basenames = [Path(c).name for c in csv_files]
        dict_file = find_data_dictionary([Path(m).name for m in members])
        has_dict = dict_file is not None

        # Compute aggregate stats accurately
        total_rows, total_cols = 0, 0
        for csv_name in csv_basenames:
            csv_path = dest_dir / csv_name
            if not csv_path.exists():
                found = list(dest_dir.rglob(csv_name))
                csv_path = found[0] if found else csv_path

            # Exact row count via streaming
            total_rows += count_csv_rows_streaming(csv_path)

            # Columns count from first line
            try:
                df_head = pd.read_csv(csv_path, nrows=1)
                total_cols = max(total_cols, len(df_head.columns))
            except Exception:
                pass

        return {
            "csv_files": csv_basenames,
            "dict_file": dict_file,
            "row_count": total_rows,
            "col_count": total_cols,
            "has_data_dictionary": has_dict,
        }
