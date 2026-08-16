"""Upload router – handles ZIP file ingestion and agent pipeline trigger."""
from __future__ import annotations

import os
import json
import zipfile
import shutil
import tempfile
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.config import get_settings
from app.schemas import DatasetCreate, UploadResponse
from app.repositories import SQLiteDatasetRepository
from app.services.upload_service import process_uploaded_zip
from app.services.log_service import log_async

router = APIRouter(prefix="/api/upload", tags=["upload"])
settings = get_settings()


@router.post("", response_model=UploadResponse)
async def upload_zip(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    """Accept a ZIP file containing CSV(s) + optional Data Dictionary."""
    if not file.filename or not file.filename.lower().endswith(".zip"):
        raise HTTPException(status_code=400, detail="Apenas ficheiros ZIP são permitidos.")

    contents = await file.read()
    size_mb = len(contents) / (1024 * 1024)
    if size_mb > settings.max_upload_size_mb:
        raise HTTPException(
            status_code=413,
            detail=f"Ficheiro demasiado grande ({size_mb:.1f} MB). Máximo: {settings.max_upload_size_mb} MB.",
        )

    repo = SQLiteDatasetRepository(db)
    try:
        result = await process_uploaded_zip(
            contents=contents,
            original_filename=file.filename,
            upload_dir=settings.upload_dir,
            repo=repo,
        )
        await log_async(
            "SUCCESS",
            "upload.upload_zip",
            f"Dataset '{result.name}' importado com sucesso ({result.row_count} linhas).",
            details={"dataset_id": result.dataset_id, "filename": file.filename},
        )
        return result
    except Exception as exc:
        await log_async(
            "CRITICAL",
            "upload.upload_zip",
            f"Falha na importação de '{file.filename}': {exc}",
            details={"filename": file.filename},
            http_method="POST",
            http_path="/api/upload",
            status_code=500,
        )
        raise
