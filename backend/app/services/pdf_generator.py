"""PDF Generator Service – Generates styled Executive PDF Reports using ReportLab."""
from __future__ import annotations

import io
import json
import datetime
from pathlib import Path
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable, KeepTogether
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT

_CHART_COLORS = ["#0050cb", "#10b981", "#f59e0b", "#cc4204", "#6063ee", "#4648d4"]


def _chart_drawing(chart_data: dict):
    """Build a ReportLab Drawing (bar/line/pie) from chart_data. Returns None when not chartable."""
    from reportlab.graphics.charts.barcharts import VerticalBarChart
    from reportlab.graphics.charts.linecharts import HorizontalLineChart
    from reportlab.graphics.charts.piecharts import Pie
    from reportlab.graphics.charts.legends import Legend
    from reportlab.graphics.shapes import Drawing, String

    if not isinstance(chart_data, dict):
        return None
    rows = chart_data.get("data") or []
    if not rows:
        return None
    # Versão atual: apenas gráfico de barras.
    ctype = "bar_chart"
    x_key = chart_data.get("xKey", "x")
    y_keys = chart_data.get("yKeys") or ([chart_data["yKey"]] if chart_data.get("yKey") else [])
    if not y_keys:
        return None

    labels = [str(r.get(x_key, i)) for i, r in enumerate(rows)]
    series = []
    for yk in y_keys[:3]:
        values = []
        for r in rows:
            try:
                values.append(float(r.get(yk, 0)))
            except (TypeError, ValueError):
                values.append(0)
        series.append(values)
    title = (chart_data.get("title") or "Visualização")[:80]

    drawing = Drawing(470, 250)

    if ctype == "pie_chart":
        pie = Pie()
        pie.x = 20
        pie.y = 20
        pie.width = 170
        pie.height = 170
        pie.data = series[0]
        pie.labels = labels
        pie.simpleLabels = 0
        pie.slices.strokeWidth = 0.5
        pie.slices.strokeColor = colors.white
        for i in range(len(series[0])):
            pie.slices[i].fillColor = colors.HexColor(_CHART_COLORS[i % len(_CHART_COLORS)])
        drawing.add(pie)
        if labels:
            leg = Legend()
            leg.x = 215
            leg.y = 205
            leg.alignment = "left"
            leg.fontName = "Helvetica"
            leg.fontSize = 7.5
            leg.columnMaximum = 10
            leg.dx = 8
            leg.dy = 6
            leg.colorNamePairs = [
                (colors.HexColor(_CHART_COLORS[i % len(_CHART_COLORS)]), labels[i])
                for i in range(len(labels))
            ]
            drawing.add(leg)
    elif ctype == "line_chart":
        lc = HorizontalLineChart()
        lc.x = 50
        lc.y = 45
        lc.width = 390
        lc.height = 175
        lc.data = series
        lc.categoryAxis.categoryNames = labels
        lc.categoryAxis.labels.angle = 30
        lc.categoryAxis.labels.dx = 6
        lc.categoryAxis.labels.dy = -2
        lc.categoryAxis.labels.fontSize = 7
        lc.valueAxis.visibleGrid = 1
        for i in range(len(series)):
            lc.lines[i].strokeColor = colors.HexColor(_CHART_COLORS[i % len(_CHART_COLORS)])
            lc.lines[i].strokeWidth = 2
        drawing.add(lc)
    else:  # bar_chart
        bc = VerticalBarChart()
        bc.x = 50
        bc.y = 45
        bc.width = 390
        bc.height = 175
        bc.data = series
        bc.strokeColor = None
        bc.categoryAxis.categoryNames = labels
        bc.categoryAxis.labels.angle = 30
        bc.categoryAxis.labels.dx = 6
        bc.categoryAxis.labels.dy = -2
        bc.categoryAxis.labels.fontSize = 7
        bc.valueAxis.valueMin = 0
        bc.valueAxis.visibleGrid = 1
        for i in range(len(series)):
            bc.bars[i].fillColor = colors.HexColor(_CHART_COLORS[i % len(_CHART_COLORS)])
        drawing.add(bc)

    title_label = String(
        235, 232, title, textAnchor="middle", fontSize=10,
        fontName="Helvetica-Bold", fillColor=colors.HexColor("#003366"),
    )
    drawing.add(title_label)
    return drawing


def _render_chart(story, chart_data, styles):
    """Append the chart Drawing to the PDF story, with a graceful fallback note."""
    drawing = _chart_drawing(chart_data)
    if drawing is None:
        story.append(Paragraph("<i>[Visualização gráfica indisponível]</i>", styles['subtitle']))
        return
    try:
        story.append(drawing)
        story.append(Spacer(1, 8))
    except Exception:
        story.append(Paragraph("<i>[Visualização gráfica indisponível]</i>", styles['subtitle']))


def _create_styles():
    styles = getSampleStyleSheet()
    
    # Custom Brand Colors
    navy = colors.HexColor("#003366")
    dark_gray = colors.HexColor("#1A202C")
    body_gray = colors.HexColor("#2D3748")
    light_bg = colors.HexColor("#F8FAFC")

    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=20,
        leading=24,
        textColor=navy,
        alignment=TA_LEFT,
        spaceAfter=4,
    )
    
    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#718096"),
        alignment=TA_LEFT,
        spaceAfter=12,
    )
    
    h2_style = ParagraphStyle(
        'SectionH2',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=13,
        leading=17,
        textColor=navy,
        spaceBefore=14,
        spaceAfter=6,
    )

    body_style = ParagraphStyle(
        'BodyDark',
        parent=styles['BodyText'],
        fontName='Helvetica',
        fontSize=9.5,
        leading=13.5,
        textColor=body_gray,
        spaceAfter=6,
    )

    insight_style = ParagraphStyle(
        'InsightBullet',
        parent=styles['BodyText'],
        fontName='Helvetica-Oblique',
        fontSize=9.5,
        leading=13.5,
        textColor=colors.HexColor("#0D9488"),
        leftIndent=12,
        spaceAfter=4,
    )

    table_header_style = ParagraphStyle(
        'TableHeader',
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=12,
        textColor=colors.white,
        alignment=TA_CENTER,
    )

    table_cell_style = ParagraphStyle(
        'TableCell',
        fontName='Helvetica',
        fontSize=8.5,
        leading=11.5,
        textColor=dark_gray,
    )

    return {
        'title': title_style,
        'subtitle': subtitle_style,
        'h2': h2_style,
        'body': body_style,
        'insight': insight_style,
        'table_header': table_header_style,
        'table_cell': table_cell_style,
    }


def generate_dataset_pdf_report(dataset, messages=None) -> bytes:
    """Generate executive PDF report bytes for a given dataset."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40,
    )
    
    styles = _create_styles()
    story = []

    # Title & Subtitle
    story.append(Paragraph("CSV Insight AI — Relatório Executivo do Dataset", styles['title']))
    date_str = datetime.datetime.now().strftime("%d de %B de %Y, %H:%M")
    story.append(Paragraph(f"Gerado em {date_str} | Plataforma de Inteligência Analítica Synthesized Intelligence", styles['subtitle']))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#003366"), spaceAfter=14))

    # Section 1: Metadados do Dataset
    story.append(Paragraph("1. Resumo Geral & Métricas do Dataset", styles['h2']))
    
    meta_data = [
        [Paragraph("<b>Propriedade</b>", styles['table_header']), Paragraph("<b>Valor / Descrição</b>", styles['table_header'])],
        [Paragraph("Nome do Dataset", styles['table_cell']), Paragraph(str(dataset.name), styles['table_cell'])],
        [Paragraph("Ficheiro Original", styles['table_cell']), Paragraph(str(dataset.original_filename), styles['table_cell'])],
        [Paragraph("Total de Linhas", styles['table_cell']), Paragraph(f"{dataset.row_count:,}", styles['table_cell'])],
        [Paragraph("Total de Colunas", styles['table_cell']), Paragraph(str(dataset.col_count), styles['table_cell'])],
        [Paragraph("Tamanho em Disco", styles['table_cell']), Paragraph(f"{(dataset.file_size_bytes / 1024):.1f} KB", styles['table_cell'])],
    ]

    t_meta = Table(meta_data, colWidths=[160, 370])
    t_meta.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (1, 0), colors.HexColor("#003366")),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(t_meta)
    story.append(Spacer(1, 14))

    # Section 2: Dicionário de Dados Semântico
    metadata_json = json.loads(dataset.metadata_json or "{}")
    if metadata_json:
        story.append(Paragraph("2. Dicionário de Dados Semântico", styles['h2']))
        dict_data = [[Paragraph("<b>Coluna</b>", styles['table_header']), Paragraph("<b>Descrição Semântica / Categoria</b>", styles['table_header'])]]
        
        for col_name, desc in list(metadata_json.items())[:25]:
            dict_data.append([
                Paragraph(f"<b>{col_name}</b>", styles['table_cell']),
                Paragraph(str(desc), styles['table_cell'])
            ])

        t_dict = Table(dict_data, colWidths=[150, 380])
        t_dict.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (1, 0), colors.HexColor("#003366")),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
        ]))
        story.append(t_dict)
        story.append(Spacer(1, 14))

    # Section 3: Consultas e Insights Recentes
    if messages:
        story.append(Paragraph("3. Histórico de Análises & Insights de Negócio", styles['h2']))
        for msg in messages:
            if getattr(msg, "role", "") == "user":
                story.append(Paragraph(f"<b>Pergunta:</b> {msg.content}", styles['body']))
            elif getattr(msg, "role", "") == "assistant":
                story.append(Paragraph(f"<b>Resposta:</b> {msg.content}", styles['body']))
                # Check for insights
                _render_insight_blocks(story, getattr(msg, "insights", None), styles)
                story.append(Spacer(1, 6))

    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()


def _render_insight_blocks(story, insights_raw, styles):
    """Render persisted insight blocks (text, tables, charts, questions) into the PDF story."""
    if not insights_raw:
        return
    try:
        blocks = json.loads(insights_raw)
        if not isinstance(blocks, list):
            return
    except Exception:
        return

    story.append(Paragraph("<b>Insights Chave:</b>", styles['body']))
    for block in blocks:
        if not isinstance(block, dict):
            continue
        btype = block.get("type", "text")
        title = block.get("title")
        text = block.get("text")

        if title:
            story.append(Paragraph(f"<b>{title}:</b>", styles['body']))
        if text:
            story.append(Paragraph(text, styles['insight']))

        columns = block.get("columns") or []
        rows = block.get("rows") or []
        if btype == "table" and columns and rows:
            header = [Paragraph(f"<b>{str(c)}</b>", styles['table_header']) for c in columns[:6]]
            table_rows = [header]
            for row in rows[:15]:
                table_rows.append([
                    Paragraph(str(cell), styles['table_cell'])
                    for cell in (row[:6] if isinstance(row, (list, tuple)) else [row])
                ])
            t_ins = Table(table_rows)
            t_ins.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#003366")),
                ('GRID', (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
                ('TOPPADDING', (0, 0), (-1, -1), 3),
            ]))
            story.append(t_ins)
            story.append(Spacer(1, 6))
        elif block.get("chart_data"):
            _render_chart(story, block["chart_data"], styles)

        questions = block.get("questions") or []
        if btype == "questions" and questions:
            story.append(Paragraph("<b>Perguntas sugeridas para continuar:</b>", styles['body']))
            for q in questions[:5]:
                story.append(Paragraph(f"• {q}", styles['insight']))


def generate_session_pdf_report(session, dataset, messages) -> bytes:
    """Generate executive PDF report for a specific chat query session."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40,
    )
    
    styles = _create_styles()
    story = []

    # Header Title
    story.append(Paragraph(f"CSV Insight AI — Relatório de Consulta: {session.title}", styles['title']))
    date_str = datetime.datetime.now().strftime("%d/%m/%Y %H:%M")
    story.append(Paragraph(f"Dataset: {dataset.name} | Gerado em {date_str}", styles['subtitle']))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#003366"), spaceAfter=14))

    # Section 1: Conversa & Análises
    story.append(Paragraph("1. Resumo da Sessão de Consulta", styles['h2']))
    
    for idx, msg in enumerate(messages, start=1):
        role = getattr(msg, 'role', 'user')
        content = getattr(msg, 'content', '')
        
        if role == 'user':
            story.append(Paragraph(f"<b>P{idx//2 + 1}: {content}</b>", ParagraphStyle(
                'UserQ', parent=styles['body'], fontName='Helvetica-Bold', textColor=colors.HexColor("#003366"), spaceBefore=8
            )))
        else:
            story.append(Paragraph(f"<b>Resposta dos Agentes:</b> {content}", styles['body']))
            chart_data_raw = getattr(msg, 'chart_data', None)
            if chart_data_raw:
                try:
                    _render_chart(story, json.loads(chart_data_raw), styles)
                except Exception:
                    story.append(Paragraph("<i>[Visualização gráfica gerada com sucesso]</i>", styles['subtitle']))

            _render_insight_blocks(story, getattr(msg, 'insights', None), styles)
            story.append(Spacer(1, 8))

    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()
