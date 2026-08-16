# CSV Insight AI Platform

Plataforma inteligente de análise de ficheiros **CSV** com arquitetura **multi-agente** baseada em **FastAPI**, **LangChain**, **SQLite** e **React (Vite + TypeScript)**.

O sistema permite importar datasets (ZIP com múltiplos CSVs + Data Dictionary opcional), compreender automaticamente a estrutura dos dados, e responder a perguntas em linguagem natural com respostas enriquecidas: texto, tabelas, gráficos e insights automáticos — tudo orquestrado por uma equipa de agentes de IA.

---

## 🎓 Sobre o Projeto

Este projeto foi desenvolvido no âmbito de um curso de especialização, conforme os seguintes dados:

| Campo | Detalhe |
|-------|---------|
| **Curso** | InsurMinds — Inteligência Artificial Aplicada a Seguros |
| **Empresa** | Instituto de Inteligência Artificial I2A2 |
| **Desafio** | Desafio 4 — Inteligência para Consulta de Arquivos CSV |
| **Grupo** | IA Journey |
| **Participante** | Arsénio António Monjane |
| **Email** | monjearse@hotmail.com |
| **Data** | 16-08-2026 |

---

## 🧠 Funcionalidades

### 📥 Importação Inteligente
- Upload de ficheiros **ZIP** com múltiplos CSVs e um **Data Dictionary** opcional.
- Validação e extração automática (Upload Agent) com contagem de linhas por *streaming*.
- Geração automática de metadados ricos: tipos semânticos das colunas, valores mais frequentes e descrições.
- Síntese automática de um **Dicionário de Dados** quando o dataset não possui um original (Dictionary Generator Agent).

### 💬 Consultas em Linguagem Natural
- Conversão da pergunta do utilizador numa **intenção de análise estruturada** (agregações, filtros, agrupamentos, rankings, tendências).
- Execução de análise Python/Pandas com *fallback* robusto para operações padrão.
- Respostas em múltiplos formatos: **texto**, **tabelas descritivas**, **gráficos** (bar/linha) e **KPIs**.
- **Insights automáticos**: 2-3 observações acionáveis em português geradas por IA.
- **Perguntas sugeridas** contextualizadas ao dataset (com botão para regenerar).
- **Cache in-memory** para responder instantaneamente a consultas idênticas.
- Exportação da consulta para **PDF** e **Excel**.

### 📊 Visualização de Datasets
- Exploração dos dados brutos com **paginação** (50 linhas/página).
- Deteção automática de **relações entre tabelas** (multi-table) a partir das colunas-chave.

### 🗂️ Histórico
- Registo de todas as consultas realizadas com resumo, tipo de resposta e duração.
- Consulta e eliminação de entradas do histórico.

### 🧭 Dashboard
- Visão geral com KPIs: datasets carregados, ficheiros, total de registos e última atualização.
- Lista de **Datasets Recentes** com ações rápidas (consultar, ver dados, eliminar).

### ⚙️ Definições & Observabilidade
- **Modelos de IA por Agente**: atribuição de modelos LLM gratuitos (Llama 3.3 70B, Qwen 2.5 72B, Gemini 2.0 Flash, DeepSeek R1, Mistral Small) a cada agente.
- **Métricas & Observabilidade**: latência média, execuções totais, cache hit rate, tokens consumidos e histórico das últimas execuções.
- **Estado dos Agentes**: tabela com o estado de saúde de cada agente (Ligado / Disponível / Erro / Desligado), modelo atribuído, atividade nas últimas 24h e recomendações.

### 📜 Logs do Sistema
- Auditoria completa de eventos, erros e sucessos com **cores por nível** (sucesso-verde, info-azul, aviso-laranja, erro/crítico-vermelho).
- **Filtros**: por tipo, intervalo de datas, pesquisa livre em mensagem/traceback.
- **Paginação** (25 registos/página) e **exportação CSV**.
- **Insights de diagnóstico** com recomendações acionáveis para os erros mais frequentes.

### 🔐 Autenticação Multi-Utilizador
- Registo e login de utilizadores com **JWT**.
- Workspaces: ambientes separados por utilizador para organizar datasets.

### 🌗 Experiência de Utilizador
- Tema **claro/escuro** alternável.
- Menu lateral **colapsável**, toasts de notificação e skeletons de carregamento.
- Interface totalmente em **português**.

---

## 🏗️ Arquitetura

### Visão Geral

```
┌─────────────────────────────┐         ┌──────────────────────────────┐
│        Frontend (React)     │  HTTP   │         Backend (FastAPI)     │
│  Vite + TypeScript + Tailwind│ ─────► │  Uvicorn · port 8000           │
│  React Query · Recharts      │  JSON   │  Rotas REST + SSE (chat)      │
└─────────────────────────────┘         └──────────────────────────────┘
                                                   │
                                    ┌──────────────┴──────────────┐
                                    │      Camada de Agentes      │
                                    │      (backend/app/agents)   │
                                    └──────────────┬──────────────┘
                                                   │ asyncio.to_thread
                                    ┌──────────────┴──────────────┐
                                    │  LLMs gratuitos via OpenRouter│
                                    │  (ChatOpenAI / LangChain)     │
                                    └─────────────────────────────┘
                                                   │
                                    ┌──────────────┴──────────────┐
                                    │       SQLite (AIO)           │
                                    │  datasets · sessions · logs  │
                                    └─────────────────────────────┘
```

### Pipeline de Agentes (Consulta)

```
Upload do ZIP
    │
    ├── UploadAgent.run()              (valida ZIP, identifica CSVs e Data Dictionary)
    │
    └── DataUnderstandingAgent.run()   (infere tipos semânticos, top_values, relações)
            └── DictionaryGeneratorAgent.run()  (sintetiza dicionário via LLM se ausente)
                                                        │
                                    (metadados enriquecidos na BD)
                                                        ▼
Pergunta do utilizador
    │
    └── run_query_crew()   (verificação do cache in-memory → miss: asyncio.to_thread)
            │
            ├── [1] QueryInterpretationAgent.run()   (AnalysisIntent via Pydantic/Structured Output)
            ├── [2] DataAnalysisAgent.run()          (geração de código Python/Pandas + fallback)
            ├── [3] VisualizationAgent.run()         (texto | tabela | gráfico | KPI)
            └── [4] InsightAgent.run()               (estatísticas globais + observações LLM)
```

### Como Funciona a Orquestração (`crew.py`)

A orquestração das consultas é feita em `backend/app/agents/crew.py`, na função `run_query_crew`, que coordena os 4 agentes em sequência:

1. **Verificação de cache** — gera uma chave SHA-256 (`dataset_id + pergunta`) e, se já existir no `QUERY_CACHE` in-memory, devolve a resposta sem chamar LLMs.
2. **QueryInterpretationAgent** — converte a pergunta em `AnalysisIntent` (Pydantic / *structured output*).
3. **DataAnalysisAgent** — gera e executa código Python/Pandas para a análise.
4. **VisualizationAgent** — decide o formato de output (texto, tabela, gráfico, KPI).
5. **InsightAgent** — calcula estatísticas globais e gera observações LLM.
6. **Agregação** — o resultado (`content`, `response_type`, `chart_data`, `table_data`, `insights`) é guardado no cache e devolvido.

**Técnicas utilizadas:**

- **`asyncio.to_thread`** — cada agente síncrono corre numa thread, mantendo a resposta assíncrona sem bloquear o event loop.
- **Métricas por agente** — cada passo regista latência, tokens e estado de cache em `AgentMetricLog` via `_record_metric`.
- **Logs estruturados** — falhas são gravadas como `CRITICAL` em `system_logs` com traceback completo.
- **Cache com eviction** — quando o `QUERY_CACHE` atinge 200 itens, o mais antigo é removido.

No upload, outro mini-pipeline (`upload_service.py`) orquestra `UploadAgent` → `DataUnderstandingAgent` (→ `DictionaryGeneratorAgent`).

### Camadas do Backend (`backend/app/`)

| Camada | Descrição |
|--------|-----------|
| `routers/` | Endpoints REST: `auth`, `workspaces`, `upload`, `datasets`, `sessions`, `chat` (SSE), `history`, `settings`, `logs`, `agent_status` |
| `agents/` | 8 agentes de IA + orquestrador `crew.py` |
| `services/` | `upload_service`, `log_service`, `multi_table_service`, `pdf_generator`, `suggestion_service` |
| `models/` | Modelos SQLAlchemy: `User`, `Workspace`, `Dataset`, `ChatSession`, `Message`, `QueryHistory`, `AgentModelSetting`, `AgentMetricLog`, `SystemLog` |
| `repositories/` | Padrão de acesso a dados (ex.: `SQLiteDatasetRepository`) |
| `schemas/` | Schemas Pydantic de entrada/saída |
| `core/` | `security.py` (hashing de palavras-passe + JWT) |
| `config.py` | Configuração via `pydantic-settings` / `.env` |

### Camadas do Frontend (`frontend/src/`)

| Camada | Descrição |
|--------|-----------|
| `pages/` | `Dashboard`, `ImportData`, `IntelligentQuery`, `DatasetView`, `History`, `Logs`, `Settings`, `Login` |
| `components/` | `ConfirmDialog`, `Toast`, `Skeleton` (reutilizáveis) |
| `layouts/` | `AppShell` (sidebar + appbar + workspace selector) |
| `contexts/` | `AuthContext` (JWT + workspaces), `ThemeContext` (claro/escuro) |
| `services/` | `api.ts` (cliente Axios com interceptor de token Bearer) |

---

## 🛠️ Stack Tecnológico

| Camada | Tecnologias |
|--------|-------------|
| **Backend** | FastAPI · Uvicorn · SQLAlchemy (async) · aiosqlite · Pydantic · pandas · numpy |
| **IA / LLM** | LangChain · ChatOpenAI (OpenRouter) · Pydantic Structured Output |
| **Autenticação** | PyJWT · passlib · bcrypt |
| **Frontend** | React 19 · Vite · TypeScript · Tailwind CSS · TanStack Query · Recharts · Axios · React Router |

---

## 🚀 Como Iniciar o Projeto

### Pré-requisitos
- **Python 3.10+**
- **Node.js 18+** e npm
- Uma chave de API **OpenRouter** (obrigatória para os agentes LLM)

### Configuração (primeira vez)

1. Instale as dependências do backend:
   ```bash
   cd backend
   python -m venv venv
   venv\Scripts\activate          # Windows
   pip install -r requirements.txt
   ```

2. Configure a chave de API no ficheiro `backend/.env`:
   ```env
   OPENROUTER_API_KEY=sua_chave_aqui
   OPENROUTER_MODEL=google/gemini-2.5-flash
   SQLITE_DB=csv_insight.db
   UPLOAD_DIR=uploads
   MAX_UPLOAD_SIZE_MB=200
   CORS_ORIGINS=http://localhost:5173
   ```

3. Instale as dependências do frontend:
   ```bash
   cd frontend
   npm install
   ```

### Arranque (comando único)

Na raiz do projeto, execute:

```bash
python start.py
```

*(alternativa: `npm start`)*

O script orquestra automaticamente:
1. **Backend FastAPI** — ativa `backend/venv`, inicia o Uvicorn com *live reload* na porta **8000**.
2. **Frontend React** — inicia o servidor de desenvolvimento Vite na porta **5173**.

### Arranque manual (serviços separados)

```bash
# Terminal 1 — Backend
cd backend
venv\Scripts\activate
uvicorn app.main:app --reload --port 8000

# Terminal 2 — Frontend
cd frontend
npm run dev
```

### Arranques alternativos
- **Windows Batch:** `start.bat`
- **PowerShell:** `.\start.ps1`

---

## 🌐 URLs de Acesso

| Serviço | URL |
|---------|-----|
| **Interface Frontend (UI)** | [http://localhost:5173](http://localhost:5173) |
| **API Backend** | [http://127.0.0.1:8000](http://127.0.0.1:8000) |
| **Documentação Swagger** | [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) |
| **Health Check** | [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health) |

---

## 🛑 Como Encerrar

Prima `Ctrl + C` na janela do terminal para parar ambos os servidores simultaneamente.

---

## ✅ Testes

O backend inclui testes de regressão (pytest):

```bash
cd backend
venv\Scripts\activate
python -m pytest tests -q
```

---

## 🗂️ Estrutura do Projeto

```
CSV Insight AI/
├── backend/
│   ├── app/
│   │   ├── agents/          # Agentes de IA + orquestrador (crew)
│   │   ├── core/            # Segurança (JWT, hashing)
│   │   ├── models/          # Modelos SQLAlchemy
│   │   ├── repositories/    # Padrão de acesso a dados
│   │   ├── routers/         # Endpoints REST/SSE
│   │   ├── schemas/         # Schemas Pydantic
│   │   ├── services/        # Serviços de negócio
│   │   ├── config.py        # Configuração (.env)
│   │   ├── database.py      # Sessão e criação de tabelas
│   │   └── main.py          # Entry point FastAPI
│   ├── tests/               # Testes pytest
│   ├── requirements.txt
│   └── .env                 # Configuração local (chave API, BD, etc.)
├── frontend/
│   └── src/
│       ├── pages/           # Páginas da aplicação
│       ├── components/      # Componentes reutilizáveis
│       ├── layouts/         # AppShell (sidebar + appbar)
│       ├── contexts/        # Auth e Theme
│       └── services/        # Cliente API (axios)
├── images/interfaces/       # Mockups de interface (referência de design)
├── planos/                  # Planeamento e documentação técnica
├── funcoes_agentes.md       # Referência das funções dos agentes
├── start.py                 # Script de arranque único
├── start.bat                # Arranque (Windows Batch)
└── start.ps1                # Arranque (PowerShell)
```

---

## 📌 Observações

- Todos os modelos LLM ativos são **gratuitos** via OpenRouter; o custo estimado é sempre `$0.00`.
- As tabelas são criadas automaticamente no arranque (`create_tables` em `database.py`).
- Os uploads ficam em `backend/uploads/` e são servidos estaticamente em `/uploads`.
- As respostas às consultas são transmitidas via **Server-Sent Events (SSE)** para atualização em tempo real do chat.
- A base de dados SQLite é criada em `backend/csv_insight.db` na primeira execução.
