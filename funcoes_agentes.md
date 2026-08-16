# Funções dos Agentes — CSV Insight AI

> Ficheiro de referência rápida para análise, melhoria e alteração das funções dos agentes.  
> Localização dos ficheiros: `backend/app/agents/`

---

## Índice

1. [Orquestrador — `crew.py`](#1-orquestrador--crewpy)
2. [UploadAgent — `upload_agent.py`](#2-uploadagent--upload_agentpy)
3. [DataUnderstandingAgent — `data_understanding_agent.py`](#3-dataunderstandingagent--data_understanding_agentpy)
4. [DictionaryGeneratorAgent — `dictionary_generator_agent.py`](#4-dictionarygeneratoragent--dictionary_generator_agentpy)
5. [QueryInterpretationAgent — `query_interpretation_agent.py`](#5-queryinterpretationagent--query_interpretation_agentpy)
6. [DataAnalysisAgent — `data_analysis_agent.py`](#6-dataanalysisagent--data_analysis_agentpy)
7. [VisualizationAgent — `visualization_agent.py`](#7-visualizationagent--visualization_agentpy)
8. [InsightAgent — `insight_agent.py`](#8-insightagent--insight_agentpy)
9. [Gestão de Modelos LLM Gratuitos por Agente — `settings.py`](#9-gestão-de-modelos-llm-gratuitos-por-agente--settingspy)
10. [Fluxo Global do Pipeline](#10-fluxo-global-do-pipeline)
11. [Excepções e Fallbacks](#11-excepções-e-fallbacks)

---

## 1. Orquestrador — `crew.py`

**Papel:** Coordena todos os agentes para responder a uma query sobre um dataset usando `asyncio.to_thread` e inclui uma camada de **Cache In-Memory** (`QUERY_CACHE`) para responder instantaneamente a consultas idênticas sem redundância de chamadas LLM.

---

## 2. UploadAgent — `upload_agent.py`

**Papel:** Valida o ZIP recebido, extrai os ficheiros, identifica CSVs e Data Dictionary, e executa contagem rápida de linhas por streaming de bytes.

---

## 3. DataUnderstandingAgent — `data_understanding_agent.py`

**Papel:** Mapeia colunas e infere o tipo semântico (`datetime`, `numeric_continuous`, `categorical`, `identifier`, `text_unstructured`). Extrai os valores mais frequentes (`top_values`) e invoca o `DictionaryGeneratorAgent` se o dicionário original for ausente.

---

## 4. DictionaryGeneratorAgent — `dictionary_generator_agent.py`

**Papel:** Analisa a estrutura e amostras das colunas dos CSVs e utiliza o modelo LLM atribuído (ex: Qwen 2.5 72B / Llama 3.3 70B) para sintetizar um **Dicionário de Dados semântico** em português com descrições detalhadas para cada coluna.

---

## 5. QueryInterpretationAgent — `query_interpretation_agent.py`

**Papel:** Converte a pergunta em linguagem natural num objeto `AnalysisIntent` utilizando schemas Pydantic e `with_structured_output` para garantir parsing estrito sem erros de JSON.

---

## 6. DataAnalysisAgent — `data_analysis_agent.py`

**Papel:** Executa a análise de dados gerando dinamicamente código Python/Pandas seguro para queries complexas (agrupamentos, pivot, estatísticas, filtros numéricos e ordenações) com um mecanismo de fallback robusto para operações padrão.

---

## 7. VisualizationAgent — `visualization_agent.py`

**Papel:** Decide o melhor formato de output (texto, tabela, gráfico, KPI) e estrutura os dados (suportando séries individuais e múltiplas `yKeys`).

---

## 8. InsightAgent — `insight_agent.py`

**Papel:** Calcula estatísticas agregadas globais (soma, média, min, max) e utiliza o modelo LLM atribuído para gerar 2-3 observações acionáveis em português.

---

## 9. Gestão de Modelos LLM Gratuitos por Agente — `settings.py`

**Papel:** Permite associar modelos LLM Gratuitos (Meta Llama 3.3 70B, Qwen 2.5 72B, Google Gemini 2.0 Flash, DeepSeek R1, Mistral Small) especificamente a cada agente individual através do painel de definições no frontend (`Settings.tsx`).

---

## 10. Fluxo Global do Pipeline

```
Upload do ZIP
    │
    ├── UploadAgent.run()  (Contagem Streaming de Linhas)
    │
    └── DataUnderstandingAgent.run()
            ├── lê Data Dictionary original (se existir)
            ├── infere tipos semânticos e top_values
            └── DictionaryGeneratorAgent.run()  (Sintetiza dicionário via LLM se ausente)

                        ↓ (metadados com descrições ricas na BD)

Query do utilizador
    │
    └── run_query_crew()  (verificação no QUERY_CACHE in-memory → se miss: asyncio.to_thread)
            │
            ├── [1] QueryInterpretationAgent.run() (Pydantic / Structured Output)
            ├── [2] DataAnalysisAgent.run() (Python Code Generation + Fallback)
            ├── [3] VisualizationAgent.run() (Suporte a múltiplas yKeys)
            └── [4] InsightAgent.run() (Estatísticas agregadas globais)
```
