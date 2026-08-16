"""Visualization Agent – decides best output format and structures chart data."""
from __future__ import annotations

import json


CHART_INTENTS = {"trend", "time_series", "comparison", "distribution"}
PIE_INTENTS = {"proportion", "share", "percentage"}
KPI_INTENTS = {"total", "count", "average", "max", "min"}

# Only the label (x-axis) column decides trend detection — a "data" column that is
# not the grouping axis must NOT force every answer into a line chart.
_DATE_TOKENS = ("período", "periodo", "data", "date", "mês", "mes", "ano", "time", "datetime", "created", "updated")


class VisualizationAgent:
    """Choose the ideal visualization type and format the data accordingly."""

    def run(self, intent: dict, analysis_result: dict) -> dict:
        """
        Returns:
        {
          "response_type": "text"|"table"|"bar_chart"|"kpi",
          # line_chart / pie_chart estão desativados nesta versão (apenas bar_chart).
          "content": "formatted markdown text",
          "chart_data": {...} | None,
          "table_data": {"columns": [...], "rows": [...]} | None
        }
        """
        data = analysis_result.get("data", [])
        columns = analysis_result.get("columns", [])
        summary = analysis_result.get("summary_text", "")
        error = analysis_result.get("error")
        intent_type = intent.get("intent", "general")
        groupby = intent.get("groupby") or []
        top_n = intent.get("top_n")

        if error and not data:
            return {"response_type": "text", "content": summary, "chart_data": None, "table_data": None}

        # Determine response type
        response_type = self._decide_type(intent_type, data, columns, groupby, top_n)

        content = summary
        chart_data = None
        table_data = None

        if response_type in ("bar_chart", "line_chart", "pie_chart"):
            chart_data = self._build_chart(response_type, data, columns, groupby, intent)
        elif response_type == "table":
            table_data = {"columns": columns, "rows": data}
            content = summary
        elif response_type == "kpi":
            content = self._format_kpi(data, columns, summary)

        return {
            "response_type": response_type,
            "content": content,
            "chart_data": chart_data,
            "table_data": table_data,
        }

    def _decide_type(self, intent_type, data, columns, groupby, top_n):
        if not data:
            return "text"
        # The label is the grouping axis (or the first column); only it can signal a trend.
        label_col = groupby[0] if groupby else (columns[0] if columns else "x")
        label_lower = str(label_col).lower()

        # Versão atual: apenas gráfico de barras. Linha/pizza ficam para versões futuras.
        if intent_type in CHART_INTENTS or intent_type in PIE_INTENTS:
            return "bar_chart"
        if label_lower and any(k in label_lower for k in _DATE_TOKENS):
            return "bar_chart"
        if (top_n or intent_type == "top_n") and len(data) <= 20:
            return "bar_chart"
        if groupby and len(data) <= 30:
            return "bar_chart"
        if len(data) == 1 and len(columns) <= 4:
            return "kpi"
        if len(data) <= 100:
            return "table"
        return "text"

    def _build_chart(self, chart_type, data, columns, groupby, intent):
        # Versão atual: apenas gráfico de barras.
        chart_type = "bar_chart"
        numeric_cols = [c for c in columns if c not in (groupby or [])]
        label_col = groupby[0] if groupby else columns[0] if columns else "x"
        
        # Support single and multi-series (yKeys)
        y_keys = numeric_cols[:3] if len(numeric_cols) > 1 else ([numeric_cols[0]] if numeric_cols else [columns[-1] if columns else "y"])

        chart_data = {
            "type": chart_type,
            "xKey": label_col,
            "yKey": y_keys[0],
            "yKeys": y_keys,
            "data": data[:50],
            "title": intent.get("raw_question", "")[:80],
        }
        return chart_data

    def _format_kpi(self, data, columns, summary):
        if data and columns:
            row = data[0]
            parts = [f"**{col}:** {row.get(col, '-')}" for col in columns]
            return "\n\n".join(parts) + f"\n\n{summary}"
        return summary
