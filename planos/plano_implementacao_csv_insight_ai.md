# Plano de Implementação – CSV Insight AI

> **Aprovado em:** 2026-08-03  
> **Versão:** 1.0

Uma plataforma full-stack de análise inteligente de CSV. Os utilizadores fazem upload de um ficheiro ZIP com um ou mais CSVs e um Data Dictionary. Um sistema multi-agente (LangChain + CrewAI + OpenRouter/Gemini) processa os dados e expõe uma interface conversacional para consultas em linguagem natural.

---

## Arquitetura

```
d:\Projectos\I2A2\Labs\CSV Insight AI\
├── backend/               ← FastAPI + LangChain + CrewAI
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py      ← lê .env
│   │   ├── database.py    ← SQLAlchemy + SQLite
│   │   ├── models/        ← ORM models
│   │   ├── schemas/       ← Pydantic schemas
│   │   ├── repositories/  ← repositórios (abstração DB)
│   │   ├── routers/       ← endpoint handlers
│   │   ├── services/      ← lógica de negócio
│   │   └── agents/        ← 6 agentes LangChain/CrewAI
│   └── uploads/           ← ZIPs e CSVs extraídos
│
└── frontend/              ← Vite + React + TypeScript
    └── src/
        ├── components/    ← componentes reutilizáveis
        ├── pages/         ← 8 páginas
        ├── layouts/       ← AppShell
        ├── hooks/         ← React Query hooks
        ├── services/      ← cliente axios
        └── contexts/      ← ThemeContext, DatasetContext
```

---

## Stack Técnica

| Camada | Tecnologias |
|---|---|
| Frontend | Vite, React 18, TypeScript, Tailwind CSS, Recharts |
| Backend | FastAPI, SQLAlchemy, SQLite → PostgreSQL |
| IA | LangChain, CrewAI, OpenRouter (Gemini 2.5 Flash) |
| LLM | `google/gemini-2.5-flash` via OpenRouter |

---

## 6 Agentes de IA

| Agente | Responsabilidade |
|---|---|
| Upload Agent | Valida ZIP, extrai CSVs e Data Dictionary |
| Data Understanding Agent | Interpreta o Data Dictionary, constrói metadados |
| Query Interpretation Agent | Converte pergunta em intenção estruturada |
| Data Analysis Agent | Executa análise Pandas com LangChain Tools |
| Visualization Agent | Decide tipo de output (texto/tabela/gráfico/KPI) |
| Insight Agent | Gera observações automáticas após cada resposta |

---

## Fluxo CrewAI

```
Upload Agent → Data Understanding → Query Interpretation
    → Data Analysis → Visualization → Insight Agent
```

---

## 8 Páginas React

| Página | Rota | Funcionalidade Principal |
|---|---|---|
| Dashboard | `/` | KPI cards + datasets recentes + "Novo Dataset" |
| Import Data | `/import` | Drag & Drop ZIP + progresso + checklist |
| Intelligent Query | `/query/:id` | Chat split-panel + gráficos + insights |
| Dataset View | `/datasets/:id` | Tabela paginada + filtros + estatísticas |
| History | `/history` | Log de consultas + abrir/duplicar/eliminar |
| Settings | `/settings` | Modelo IA, API Keys, agentes, tema |

---

## Design System

**Synthesized Intelligence** (tokens de `DESIGN.md`):
- Primary: `#0050cb` | Secondary: `#4648d4` | Surface: `#faf8ff`
- Fonte: Inter (todos os pesos) + Material Symbols Outlined
- Tailwind `theme.extend` com todos os tokens de cor/radius/spacing

---

## Fases de Entrega

| Fase | Entregável |
|---|---|
| 1 | Scaffolds do projeto (frontend + backend) ✓ |
| 2 | Camada de base de dados (SQLite + repositórios) ✓ |
| 3 | Routers FastAPI + 6 Agentes IA |
| 4 | 8 Páginas React + Design System |
| 5 | Integração, gráficos, exportação, polish |
| 6 | Verificação e walkthrough |

> **Base de dados:** Começa como **SQLite**. A abstração de repositórios permite migração futura para PostgreSQL sem alterar a lógica de negócio.
