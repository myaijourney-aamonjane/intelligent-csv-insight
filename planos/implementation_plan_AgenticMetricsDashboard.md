# Implementation Plan - Executive PDF Report & Formatted Excel Export

Implement executive PDF reporting and styled Excel exports according to proposal #2 of [propostas_proximas_melhorias.md](file:///d:/Projectos/I2A2/Labs/CSV%20Insight%20AI/planos/propostas_proximas_melhorias.md).

## Proposed Changes

### Backend Excel Generator
#### [MODIFY] [datasets.py](file:///d:/Projectos/I2A2/Labs/CSV%20Insight%20AI/backend/app/routers/datasets.py)
- Upgrade `/api/datasets/{id}/export/excel` using `openpyxl` with custom formatting:
  - Header styling (Navy background `#003366`, white bold text).
  - Auto-adjusted column widths.
  - Alternating zebra row fills (`#F8FAFC`).
  - Added "Resumo Executivo" tab with dataset metadata, total rows/cols, dictionary overview.

### Backend Executive PDF Generator
#### [NEW] [pdf_generator.py](file:///d:/Projectos/I2A2/Labs/CSV%20Insight%20AI/backend/app/services/pdf_generator.py)
- Utility using `reportlab` to build PDF documents:
  - Header banner with `CSV Insight AI` branding and generation date.
  - Executive summary block with dataset stats.
  - Data Dictionary table.
  - AI Insights & Queries section.

#### [MODIFY] [datasets.py](file:///d:/Projectos/I2A2/Labs/CSV%20Insight%20AI/backend/app/routers/datasets.py)
- Add `/api/datasets/{id}/export/pdf` endpoint returning executive PDF file.

#### [MODIFY] [chat.py](file:///d:/Projectos/I2A2/Labs/CSV%20Insight%20AI/backend/app/routers/chat.py)
- Add `/api/sessions/{session_id}/export/pdf` endpoint returning query session executive PDF report.

### Frontend Export Buttons
#### [MODIFY] [api.ts](file:///d:/Projectos/I2A2/Labs/CSV%20Insight%20AI/frontend/src/services/api.ts)
- Add download helpers for PDF export endpoints.

#### [MODIFY] [DatasetView.tsx](file:///d:/Projectos/I2A2/Labs/CSV%20Insight%20AI/frontend/src/pages/DatasetView.tsx)
- Add "Exportar Relatório PDF" button and updated "Exportar Excel Formatado".

#### [MODIFY] [IntelligentQuery.tsx](file:///d:/Projectos/I2A2/Labs/CSV%20Insight%20AI/frontend/src/pages/IntelligentQuery.tsx)
- Add "Exportar Relatório em PDF" button in session header/actions.

## Verification Plan

### Automated & Manual Verification
- Test generating PDF for dataset and session.
- Validate Excel generation openpyxl formatting.
- Verify file download triggers in browser/frontend.
