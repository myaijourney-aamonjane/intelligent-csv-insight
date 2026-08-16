"""Datasets router – CRUD for loaded datasets."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
import asyncio
import json

from app.database import get_db
from app.schemas import DatasetOut
from app.repositories import SQLiteDatasetRepository
from app.services.log_service import log_async
from app.agents.crew import _cache_delete_dataset

router = APIRouter(prefix="/api/datasets", tags=["datasets"])


@router.get("", response_model=list[DatasetOut])
async def list_datasets(db: AsyncSession = Depends(get_db)):
    repo = SQLiteDatasetRepository(db)
    return await repo.list_all()


@router.get("/{dataset_id}", response_model=DatasetOut)
async def get_dataset(dataset_id: int, db: AsyncSession = Depends(get_db)):
    repo = SQLiteDatasetRepository(db)
    dataset = await repo.get_by_id(dataset_id)
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset não encontrado.")
    return dataset


@router.delete("/{dataset_id}")
async def delete_dataset(dataset_id: int, db: AsyncSession = Depends(get_db)):
    repo = SQLiteDatasetRepository(db)
    deleted = await repo.delete(dataset_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Dataset não encontrado.")
    await asyncio.to_thread(_cache_delete_dataset, dataset_id)
    await log_async(
        "SUCCESS",
        "datasets.delete_dataset",
        f"Dataset {dataset_id} eliminado.",
        details={"dataset_id": dataset_id},
    )
    return {"message": "Dataset eliminado com sucesso."}


@router.get("/{dataset_id}/preview")
async def preview_dataset(
    dataset_id: int,
    page: int = 1,
    page_size: int = 50,
    db: AsyncSession = Depends(get_db),
):
    """Return paginated raw CSV data for the Dataset View page."""
    import pandas as pd
    from pathlib import Path
    from app.services.multi_table_service import read_csv_safe

    repo = SQLiteDatasetRepository(db)
    dataset = await repo.get_by_id(dataset_id)
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset não encontrado.")

    csv_files = json.loads(dataset.csv_files or "[]")
    if not csv_files:
        raise HTTPException(status_code=404, detail="Nenhum CSV encontrado neste dataset.")

    csv_path = Path(dataset.storage_path) / csv_files[0]
    if not csv_path.exists():
        raise HTTPException(status_code=404, detail="Ficheiro CSV não encontrado no servidor.")

    df = read_csv_safe(csv_path, nrows=page_size * page)
    total_rows = dataset.row_count
    start = (page - 1) * page_size
    chunk = df.iloc[start : start + page_size]

    return {
        "columns": chunk.columns.tolist(),
        "rows": chunk.fillna("").values.tolist(),
        "total_rows": total_rows,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, (total_rows + page_size - 1) // page_size),
    }



@router.get("/{dataset_id}/suggested-questions")
async def get_suggested_questions(
    dataset_id: int,
    refresh: int = 0,
    session_id: int | None = None,
    db: AsyncSession = Depends(get_db),
):
    """Return dataset-aware suggested questions for the Intelligent Query page.

    `refresh` seeds the random generator so the frontend can offer a fresh set
    of (data-driven) questions on demand.

    When `session_id` is provided, questions already asked by the user in that
    session are excluded (deduplication across the conversation).
    """
    from app.services.suggestion_service import generate_suggested_questions
    from app.repositories import SQLiteMessageRepository

    repo = SQLiteDatasetRepository(db)
    dataset = await repo.get_by_id(dataset_id)
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset não encontrado.")

    asked_questions: list[str] = []
    if session_id:
        msg_repo = SQLiteMessageRepository(db)
        msgs = await msg_repo.list_by_session(session_id)
        asked_questions = [m.content for m in msgs if m.role == "user"]

    metadata = json.loads(dataset.metadata_json or "{}")
    return generate_suggested_questions(
        metadata,
        dataset.name,
        refresh=refresh,
        asked_questions=asked_questions,
    )


@router.get("/{dataset_id}/relations")
async def get_dataset_relations(dataset_id: int, db: AsyncSession = Depends(get_db)):
    """Return detected relational key map stored in dataset metadata_json."""
    from pathlib import Path
    from app.services.multi_table_service import detect_relations

    repo = SQLiteDatasetRepository(db)
    dataset = await repo.get_by_id(dataset_id)
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset não encontrado.")

    metadata = json.loads(dataset.metadata_json or "{}")
    relations = metadata.get("relations", [])

    # If relations not yet computed (legacy datasets), compute on the fly
    if not relations:
        csv_files = json.loads(dataset.csv_files or "[]")
        if len(csv_files) > 1:
            try:
                relations = detect_relations(csv_files, Path(dataset.storage_path))
            except Exception:
                relations = []

    return {
        "dataset_id": dataset_id,
        "table_count": len(json.loads(dataset.csv_files or "[]")),
        "relations": relations,
    }


@router.get("/{dataset_id}/export/excel")

async def export_excel(dataset_id: int, db: AsyncSession = Depends(get_db)):
    """Export formatted dataset to Excel (.xlsx) with Executive Summary and custom openpyxl styling."""
    import pandas as pd
    from pathlib import Path
    from fastapi.responses import Response
    import io
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    from app.services.multi_table_service import read_csv_safe

    repo = SQLiteDatasetRepository(db)
    dataset = await repo.get_by_id(dataset_id)
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset não encontrado.")

    csv_files = json.loads(dataset.csv_files or "[]")
    if not csv_files:
        raise HTTPException(status_code=404, detail="Nenhum CSV encontrado.")

    csv_path = Path(dataset.storage_path) / csv_files[0]
    df = read_csv_safe(csv_path)

    wb = openpyxl.Workbook()
    # Sheet 1: Resumo Executivo
    ws_summary = wb.active
    ws_summary.title = "Resumo Executivo"
    ws_summary.views.sheetView[0].showGridLines = True

    # Header styling
    title_font = Font(name="Calibri", size=16, bold=True, color="003366")
    label_font = Font(name="Calibri", size=11, bold=True, color="333333")
    val_font = Font(name="Calibri", size=11, color="555555")
    header_fill = PatternFill(start_color="003366", end_color="003366", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    zebra_fill = PatternFill(start_color="F8FAFC", end_color="F8FAFC", fill_type="solid")
    thin_border = Border(
        left=Side(style='thin', color='DDDDDD'),
        right=Side(style='thin', color='DDDDDD'),
        top=Side(style='thin', color='DDDDDD'),
        bottom=Side(style='thin', color='DDDDDD')
    )

    # Title block
    ws_summary["A1"] = "CSV Insight AI — Relatório Executivo do Dataset"
    ws_summary["A1"].font = title_font

    summary_rows = [
        ("Nome do Dataset", dataset.name),
        ("Ficheiro Original", dataset.original_filename),
        ("Total de Linhas", f"{dataset.row_count:,}"),
        ("Total de Colunas", str(dataset.col_count)),
        ("Tamanho do Ficheiro", f"{(dataset.file_size_bytes / 1024):.1f} KB"),
        ("Data de Importação", dataset.created_at.strftime("%d/%m/%Y %H:%M") if dataset.created_at else "-"),
    ]

    for idx, (label, val) in enumerate(summary_rows, start=3):
        ws_summary[f"A{idx}"] = label
        ws_summary[f"A{idx}"].font = label_font
        ws_summary[f"B{idx}"] = val
        ws_summary[f"B{idx}"].font = val_font

    # Column descriptions table if metadata exists
    metadata = json.loads(dataset.metadata_json or "{}")
    if metadata:
        ws_summary["A11"] = "Dicionário de Dados Semântico"
        ws_summary["A11"].font = Font(name="Calibri", size=13, bold=True, color="003366")
        
        headers = ["Coluna", "Descrição Semântica / Tipo"]
        for c_idx, h in enumerate(headers, start=1):
            cell = ws_summary.cell(row=13, column=c_idx, value=h)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center")

        for r_idx, (col_name, desc) in enumerate(metadata.items(), start=14):
            c1 = ws_summary.cell(row=r_idx, column=1, value=col_name)
            c2 = ws_summary.cell(row=r_idx, column=2, value=str(desc))
            c1.font = label_font
            c2.font = val_font
            if r_idx % 2 == 1:
                c1.fill = zebra_fill
                c2.fill = zebra_fill

    ws_summary.column_dimensions["A"].width = 28
    ws_summary.column_dimensions["B"].width = 60

    # Sheet 2: Data Table
    ws_data = wb.create_sheet(title="Dados do Dataset")
    ws_data.views.sheetView[0].showGridLines = True

    # Headers
    for c_idx, col_name in enumerate(df.columns, start=1):
        cell = ws_data.cell(row=1, column=c_idx, value=str(col_name))
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    # Data rows (limit to first 10,000 for excel performance)
    for r_idx, row_vals in enumerate(df.head(10000).values, start=2):
        use_zebra = (r_idx % 2 == 1)
        for c_idx, val in enumerate(row_vals, start=1):
            cell = ws_data.cell(row=r_idx, column=c_idx, value=val if pd.notna(val) else "")
            cell.border = thin_border
            if use_zebra:
                cell.fill = zebra_fill

    # Auto adjust column widths
    for col in ws_data.columns:
        max_len = max(len(str(cell.value or '')) for cell in col[:50])
        col_letter = get_column_letter(col[0].column)
        ws_data.column_dimensions[col_letter].width = min(max(max_len + 3, 12), 50)

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    headers = {"Content-Disposition": f'attachment; filename="{dataset.name}_Executivo.xlsx"'}
    return Response(
        content=output.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers=headers,
    )


@router.get("/{dataset_id}/export/csv")
async def export_csv(dataset_id: int, db: AsyncSession = Depends(get_db)):
    """Export raw dataset as downloadable CSV file."""
    from pathlib import Path
    from fastapi.responses import FileResponse

    repo = SQLiteDatasetRepository(db)
    dataset = await repo.get_by_id(dataset_id)
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset não encontrado.")

    csv_files = json.loads(dataset.csv_files or "[]")
    if not csv_files:
        raise HTTPException(status_code=404, detail="Nenhum CSV encontrado.")

    csv_path = Path(dataset.storage_path) / csv_files[0]
    return FileResponse(
        path=csv_path,
        filename=f"{dataset.name}.csv",
        media_type="text/csv",
    )


@router.get("/{dataset_id}/export/pdf")
async def export_pdf(dataset_id: int, db: AsyncSession = Depends(get_db)):
    """Export executive PDF report for the dataset."""
    from fastapi.responses import Response
    from app.services.pdf_generator import generate_dataset_pdf_report

    repo = SQLiteDatasetRepository(db)
    dataset = await repo.get_by_id(dataset_id)
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset não encontrado.")

    pdf_bytes = generate_dataset_pdf_report(dataset)
    headers = {"Content-Disposition": f'attachment; filename="{dataset.name}_Relatorio_Executivo.pdf"'}
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers=headers,
    )


