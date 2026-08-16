"""Upload service – ties Upload Agent + Data Understanding Agent together."""
from __future__ import annotations

import json
from pathlib import Path

from app.agents.upload_agent import UploadAgent
from app.agents.data_understanding_agent import DataUnderstandingAgent
from app.repositories import SQLiteDatasetRepository
from app.schemas import DatasetCreate, UploadResponse


async def process_uploaded_zip(
    contents: bytes,
    original_filename: str,
    upload_dir: str,
    repo: SQLiteDatasetRepository,
) -> UploadResponse:
    """Run Upload + DataUnderstanding agents and persist a Dataset record."""
    import asyncio
    loop = asyncio.get_event_loop()

    dataset_name = original_filename.rsplit(".", 1)[0]
    base_dir = Path(upload_dir)

    # Upload Agent (sync, run in thread)
    upload_agent = UploadAgent()
    upload_result = await loop.run_in_executor(
        None,
        upload_agent.run,
        contents,
        base_dir,
    )

    csv_files = upload_result["csv_files"]
    row_count = upload_result["row_count"]
    col_count = upload_result["col_count"]
    dict_file = upload_result.get("dict_file")
    has_dict = upload_result["has_data_dictionary"]

    # Data Understanding Agent
    understanding_agent = DataUnderstandingAgent()
    metadata = await loop.run_in_executor(
        None,
        understanding_agent.run,
        csv_files,
        dict_file,
        base_dir,
    )
    metadata_json = json.dumps(metadata, ensure_ascii=False)

    # Persist to DB
    dataset_create = DatasetCreate(
        name=dataset_name,
        original_filename=original_filename,
        storage_path=str(base_dir.resolve()),
        row_count=row_count,
        col_count=col_count,
        file_size_bytes=len(contents),
        csv_files=json.dumps(csv_files, ensure_ascii=False),
        metadata_json=metadata_json,
    )
    dataset = await repo.create(dataset_create)

    return UploadResponse(
        dataset_id=dataset.id,
        name=dataset_name,
        csv_files=csv_files,
        row_count=row_count,
        col_count=col_count,
        has_data_dictionary=has_dict,
        message=f"Dataset '{dataset_name}' carregado com sucesso! "
                f"{len(csv_files)} CSV(s), {row_count:,} linhas.",
    )
