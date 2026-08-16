"""Dictionary Generator Agent – generates a synthetic Data Dictionary using LLM when missing."""
from __future__ import annotations

import json
from pathlib import Path
import pandas as pd

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from app.config import get_settings
from app.database import SessionLocal
from app.routers.settings import get_agent_model_config


class DictionaryGeneratorAgent:
    """Generate rich column descriptions and a synthetic Data Dictionary using LLM."""

    def __init__(self, model_name: str | None = None):
        settings = get_settings()

        # Fetch model setting from DB if not explicitly passed
        if not model_name:
            try:
                db = SessionLocal()
                try:
                    cfg = get_agent_model_config(db, "DictionaryGeneratorAgent")
                    model_name = cfg["model_name"]
                finally:
                    db.close()
            except Exception:
                model_name = settings.openrouter_model

        self.model_name = model_name or settings.openrouter_model
        self.llm = ChatOpenAI(
            openai_api_key=settings.openrouter_api_key,
            openai_api_base="https://openrouter.ai/api/v1",
            model_name=self.model_name,
            temperature=0.2,
            max_tokens=1024,
        )

    def run(self, csv_columns_info: list[dict]) -> dict[str, str]:
        """
        Input csv_columns_info format:
        [
            {"name": "col_1", "dtype": "int64", "sample": ["10", "20", "30"]},
            ...
        ]

        Returns dict mapping column_name -> generated description:
        {
            "col_1": "Descrição semântica em português...",
            ...
        }
        """
        if not csv_columns_info:
            return {}

        prompt_data = json.dumps(csv_columns_info, ensure_ascii=False, indent=2)

        system = (
            "Você é um especialista em Ciência de Dados e Engenharia de Dados. "
            "A sua tarefa é analisar os nomes de colunas, tipos de dados e amostras de valores de um dataset "
            "e gerar uma descrição semântica clara, concisa e precisa em português para CADA coluna.\n"
            "Responda APENAS com um objeto JSON válido mapeando o nome de cada coluna para a sua descrição. "
            "Sem texto adicional, sem explicações em markdown."
        )

        human = (
            f"Estrutura e amostra do dataset:\n{prompt_data}\n\n"
            "Retorne um JSON no formato:\n"
            '{\n  "nome_da_coluna": "Descrição detalhada do significado e utilidade da coluna..."\n}'
        )

        try:
            response = self.llm.invoke([SystemMessage(content=system), HumanMessage(content=human)])
            raw = response.content.strip()

            if raw.startswith("```"):
                raw = raw.split("```")[1]
                if raw.startswith("json"):
                    raw = raw[4:]

            descriptions = json.loads(raw)
            if isinstance(descriptions, dict):
                return {str(k): str(v) for k, v in descriptions.items()}
        except Exception as exc:
            pass

        # Fallback if LLM fails: generate simple default descriptions
        fallback = {}
        for col in csv_columns_info:
            c_name = col.get("name", "")
            dtype = col.get("dtype", "desconhecido")
            fallback[c_name] = f"Coluna '{c_name}' (tipo: {dtype})."

        return fallback
