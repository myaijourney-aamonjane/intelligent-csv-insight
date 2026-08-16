import { useState } from 'react';

const SECTIONS = [
    { id: 'visao-geral', icon: 'rocket_launch', label: 'Visão Geral', title: 'Visão Geral' },
    { id: 'sobre-projeto', icon: 'school', label: 'Sobre o Projeto', title: 'Sobre o Projeto' },
    { id: 'funcionalidades', icon: 'widgets', label: 'Funcionalidades', title: 'Funcionalidades' },
    { id: 'arquitetura', icon: 'account_tree', label: 'Arquitetura', title: 'Arquitetura' },
    { id: 'stack', icon: 'layers', label: 'Stack Tecnológico', title: 'Stack Tecnológico' },
    { id: 'como-iniciar', icon: 'play_circle', label: 'Como Iniciar', title: 'Como Iniciar o Projeto' },
    { id: 'urls', icon: 'link', label: 'URLs de Acesso', title: 'URLs de Acesso' },
    { id: 'testes', icon: 'fact_check', label: 'Testes', title: 'Testes' },
    { id: 'estrutura', icon: 'folder', label: 'Estrutura do Projeto', title: 'Estrutura do Projeto' },
    { id: 'observacoes', icon: 'info', label: 'Observações', title: 'Observações' },
];

function CodeBlock({ children }: { children: React.ReactNode }) {
    return (
        <pre className="whitespace-pre-wrap bg-surface-container-low border border-outline-variant rounded-xl p-4 font-mono text-xs text-on-surface overflow-x-auto">
            {children}
        </pre>
    );
}

function SubHeading({ icon, children }: { icon?: string; children: React.ReactNode }) {
    return (
        <h3 className="text-label-lg font-bold text-on-surface flex items-center gap-2 mt-6 mb-3">
            {icon && <span className="material-symbols-outlined text-primary text-xl">{icon}</span>}
            {children}
        </h3>
    );
}

export default function Documentation() {
    const [activeSection, setActiveSection] = useState('visao-geral');

    const scrollTo = (id: string) => {
        setActiveSection(id);
        document.getElementById(id)?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    };

    return (
        <div className="flex gap-8 items-start max-w-[1200px]">
            {/* Sidebar de navegação */}
            <aside className="hidden lg:block w-56 shrink-0 sticky top-24">
                <nav className="card p-3 space-y-1">
                    {SECTIONS.map(s => (
                        <button
                            key={s.id}
                            onClick={() => scrollTo(s.id)}
                            className={`w-full flex items-center gap-2 px-3 py-2 rounded-lg text-left text-label-sm font-bold transition-colors ${activeSection === s.id
                                ? 'bg-primary-container text-on-primary-container'
                                : 'text-on-surface-variant hover:bg-surface-variant/30'
                            }`}
                        >
                            <span className="material-symbols-outlined text-lg">{s.icon}</span>
                            {s.label}
                        </button>
                    ))}
                </nav>
            </aside>

            {/* Conteúdo */}
            <div className="flex-1 min-w-0 space-y-6">
                {/* Header */}
                <section className="page-header">
                    <h2 className="page-title flex items-center gap-2">
                        <span className="material-symbols-outlined text-primary">menu_book</span>
                        Documentação
                    </h2>
                    <p className="page-subtitle">
                        Guia completo da plataforma CSV Insight AI — funcionalidades, arquitetura e instruções de utilização.
                    </p>
                </section>

                {/* Visão Geral */}
                <section id="visao-geral" className="card p-6 space-y-3">
                    <div className="flex items-center gap-2">
                        <span className="material-symbols-outlined text-primary">rocket_launch</span>
                        <h3 className="text-headline-sm font-bold text-on-surface">Visão Geral</h3>
                    </div>
                    <p className="text-body-md text-on-surface-variant">
                        Plataforma inteligente de análise de ficheiros <strong className="text-on-surface">CSV</strong> com arquitetura <strong className="text-on-surface">multi-agente</strong> baseada em <strong className="text-on-surface">FastAPI</strong>, <strong className="text-on-surface">LangChain</strong>, <strong className="text-on-surface">SQLite</strong> e <strong className="text-on-surface">React (Vite + TypeScript)</strong>.
                    </p>
                    <p className="text-body-md text-on-surface-variant">
                        O sistema permite importar datasets (ZIP com múltiplos CSVs + Data Dictionary opcional), compreender automaticamente a estrutura dos dados, e responder a perguntas em linguagem natural com respostas enriquecidas: texto, tabelas, gráficos e insights automáticos — tudo orquestrado por uma equipa de agentes de IA.
                    </p>
                </section>

                {/* Sobre o Projeto */}
                <section id="sobre-projeto" className="space-y-3">
                    <div className="flex items-center gap-2">
                        <span className="material-symbols-outlined text-primary">school</span>
                        <h3 className="text-headline-sm font-bold text-on-surface">Sobre o Projeto</h3>
                    </div>
                    <div className="card p-6">
                        <p className="text-body-md text-on-surface-variant mb-4">
                            Este projeto foi desenvolvido no âmbito de um curso de especialização, conforme os seguintes dados:
                        </p>
                        <div className="overflow-x-auto">
                            <table className="w-full text-left text-body-sm">
                                <tbody className="divide-y divide-outline-variant/40">
                                    {[
                                        ['Curso', 'InsurMinds — Inteligência Artificial Aplicada a Seguros'],
                                        ['Empresa', 'Instituto de Inteligência Artificial I2A2'],
                                        ['Desafio', 'Desafio 4 — Inteligência para Consulta de Arquivos CSV'],
                                        ['Grupo', 'IA Journey'],
                                        ['Participante', 'Arsénio António Monjane'],
                                        ['Email', 'monjearse@hotmail.com'],
                                        ['Data', '16-08-2026'],
                                    ].map(([k, v]) => (
                                        <tr key={k} className="hover:bg-surface-variant/20">
                                            <td className="py-3 px-4 font-semibold text-on-surface w-40">{k}</td>
                                            <td className="py-3 px-4 text-on-surface-variant">{v}</td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    </div>
                </section>

                {/* Funcionalidades */}
                <section id="funcionalidades" className="space-y-3">
                    <div className="flex items-center gap-2">
                        <span className="material-symbols-outlined text-primary">widgets</span>
                        <h3 className="text-headline-sm font-bold text-on-surface">Funcionalidades</h3>
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        <FeatureCard
                            icon="upload_file"
                            title="Importação Inteligente"
                            points={[
                                'Upload de ficheiros ZIP com múltiplos CSVs e um Data Dictionary opcional.',
                                'Validação e extração automática com contagem de linhas por streaming.',
                                'Geração de metadados ricos: tipos semânticos, valores frequentes e descrições.',
                                'Síntese automática de Dicionário de Dados quando não existe original.',
                            ]}
                        />
                        <FeatureCard
                            icon="chat"
                            title="Consultas em Linguagem Natural"
                            points={[
                                'Conversão da pergunta numa intenção de análise estruturada.',
                                'Análise Python/Pandas com fallback robusto.',
                                'Respostas em texto, tabelas descritivas, gráficos (bar/linha) e KPIs.',
                                'Insights automáticos (2-3 observações acionáveis em português).',
                                'Perguntas sugeridas contextualizadas + cache in-memory.',
                                'Exportação da consulta para PDF e Excel.',
                            ]}
                        />
                        <FeatureCard
                            icon="table_chart"
                            title="Visualização de Datasets"
                            points={[
                                'Exploração dos dados brutos com paginação (50 linhas/página).',
                                'Deteção automática de relações entre tabelas (multi-table).',
                            ]}
                        />
                        <FeatureCard
                            icon="history"
                            title="Histórico"
                            points={[
                                'Registo de todas as consultas com resumo, tipo de resposta e duração.',
                                'Consulta e eliminação de entradas do histórico.',
                            ]}
                        />
                        <FeatureCard
                            icon="space_dashboard"
                            title="Dashboard"
                            points={[
                                'KPIs: datasets carregados, ficheiros, total de registos e última atualização.',
                                'Lista de datasets recentes com ações rápidas (consultar, ver, eliminar).',
                            ]}
                        />
                        <FeatureCard
                            icon="settings"
                            title="Definições & Observabilidade"
                            points={[
                                'Atribuição de modelos LLM gratuitos a cada agente.',
                                'Métricas: latência média, execuções, cache hit rate e tokens.',
                                'Estado dos agentes: Ligado / Disponível / Erro / Desligado.',
                            ]}
                        />
                        <FeatureCard
                            icon="terminal"
                            title="Logs do Sistema"
                            points={[
                                'Auditoria completa com cores por nível (sucesso, info, aviso, erro/crítico).',
                                'Filtros por tipo, intervalo de datas e pesquisa livre.',
                                'Paginação (25/página) e exportação CSV.',
                                'Insights de diagnóstico com recomendações acionáveis.',
                            ]}
                        />
                        <FeatureCard
                            icon="lock"
                            title="Autenticação Multi-Utilizador"
                            points={[
                                'Registo e login com JWT.',
                                'Workspaces: ambientes separados por utilizador para organizar datasets.',
                            ]}
                        />
                    </div>
                </section>

                {/* Arquitetura */}
                <section id="arquitetura" className="space-y-3">
                    <div className="flex items-center gap-2">
                        <span className="material-symbols-outlined text-primary">account_tree</span>
                        <h3 className="text-headline-sm font-bold text-on-surface">Arquitetura</h3>
                    </div>

                    <div className="card p-6 space-y-4">
                        <SubHeading icon="diagram">Visão Geral</SubHeading>
                        <CodeBlock>{`┌─────────────────────────────┐         ┌──────────────────────────────┐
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
                                    └─────────────────────────────┘`}</CodeBlock>
                    </div>

                    <div className="card p-6 space-y-4">
                        <SubHeading icon="hub">Pipeline de Agentes (Consulta)</SubHeading>
                        <CodeBlock>{`Upload do ZIP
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
            └── [4] InsightAgent.run()               (estatísticas globais + observações LLM)`}</CodeBlock>
                    </div>

                    <div className="card p-6 space-y-4">
                        <SubHeading icon="sync_alt">Como Funciona a Orquestração (<span className="font-mono text-sm">crew.py</span>)</SubHeading>
                        <p className="text-body-md text-on-surface-variant">
                            A orquestração das consultas é feita em <span className="font-mono text-xs">backend/app/agents/crew.py</span>, na função <span className="font-mono text-xs">run_query_crew</span>, que coordena os 4 agentes em sequência:
                        </p>
                        <ol className="list-decimal list-inside text-body-md text-on-surface-variant space-y-1.5">
                            <li><strong className="text-on-surface">Verificação de cache</strong> — gera uma chave SHA-256 (<span className="font-mono text-xs">dataset_id + pergunta</span>) e, se já existir no <span className="font-mono text-xs">QUERY_CACHE</span> in-memory, devolve a resposta sem chamar LLMs.</li>
                            <li><strong className="text-on-surface">QueryInterpretationAgent</strong> — converte a pergunta em <span className="font-mono text-xs">AnalysisIntent</span> (Pydantic / structured output).</li>
                            <li><strong className="text-on-surface">DataAnalysisAgent</strong> — gera e executa código Python/Pandas para a análise.</li>
                            <li><strong className="text-on-surface">VisualizationAgent</strong> — decide o formato de output (texto, tabela, gráfico, KPI).</li>
                            <li><strong className="text-on-surface">InsightAgent</strong> — calcula estatísticas globais e gera observações LLM.</li>
                            <li><strong className="text-on-surface">Agregação</strong> — o resultado (<span className="font-mono text-xs">content</span>, <span className="font-mono text-xs">response_type</span>, <span className="font-mono text-xs">chart_data</span>, <span className="font-mono text-xs">table_data</span>, <span className="font-mono text-xs">insights</span>) é guardado no cache e devolvido.</li>
                        </ol>
                        <SubHeading icon="bolt">Técnicas utilizadas</SubHeading>
                        <ul className="list-disc list-inside text-body-md text-on-surface-variant space-y-1.5">
                            <li><span className="font-mono text-xs">asyncio.to_thread</span> — cada agente síncrono corre numa thread, mantendo a resposta assíncrona sem bloquear o event loop.</li>
                            <li><strong className="text-on-surface">Métricas por agente</strong> — cada passo regista latência, tokens e estado de cache em <span className="font-mono text-xs">AgentMetricLog</span> via <span className="font-mono text-xs">_record_metric</span>.</li>
                            <li><strong className="text-on-surface">Logs estruturados</strong> — falhas são gravadas como <span className="font-mono text-xs">CRITICAL</span> em <span className="font-mono text-xs">system_logs</span> com traceback completo.</li>
                            <li><strong className="text-on-surface">Cache com eviction</strong> — quando o <span className="font-mono text-xs">QUERY_CACHE</span> atinge 200 itens, o mais antigo é removido.</li>
                        </ul>
                        <p className="text-body-sm text-on-surface-variant">
                            No upload, outro mini-pipeline (<span className="font-mono text-xs">upload_service.py</span>) orquestra <span className="font-mono text-xs">UploadAgent</span> → <span className="font-mono text-xs">DataUnderstandingAgent</span> (→ <span className="font-mono text-xs">DictionaryGeneratorAgent</span>).
                        </p>
                    </div>

                    <div className="card p-6 space-y-4">
                        <SubHeading icon="code_blocks">Camadas do Backend (<span className="font-mono text-sm">backend/app/</span>)</SubHeading>
                        <div className="overflow-x-auto">
                            <table className="w-full text-left text-body-sm">
                                <thead>
                                    <tr className="border-b border-outline-variant/60 text-xs font-bold uppercase tracking-wider text-on-surface-variant">
                                        <th className="py-3 px-4">Camada</th>
                                        <th className="py-3 px-4">Descrição</th>
                                    </tr>
                                </thead>
                                <tbody className="divide-y divide-outline-variant/40">
                                    {[
                                        ['routers/', 'Endpoints REST: auth, workspaces, upload, datasets, sessions, chat (SSE), history, settings, logs, agent_status'],
                                        ['agents/', '8 agentes de IA + orquestrador crew.py'],
                                        ['services/', 'upload_service, log_service, multi_table_service, pdf_generator, suggestion_service'],
                                        ['models/', 'Modelos SQLAlchemy: User, Workspace, Dataset, ChatSession, Message, QueryHistory, AgentModelSetting, AgentMetricLog, SystemLog'],
                                        ['repositories/', 'Padrão de acesso a dados (ex.: SQLiteDatasetRepository)'],
                                        ['schemas/', 'Schemas Pydantic de entrada/saída'],
                                        ['core/', 'security.py (hashing de palavras-passe + JWT)'],
                                        ['config.py', 'Configuração via pydantic-settings / .env'],
                                    ].map(([layer, desc]) => (
                                        <tr key={layer} className="hover:bg-surface-variant/20">
                                            <td className="py-3 px-4 font-mono text-xs font-semibold text-on-surface">{layer}</td>
                                            <td className="py-3 px-4 text-on-surface-variant">{desc}</td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    </div>

                    <div className="card p-6 space-y-4">
                        <SubHeading icon="window">Camadas do Frontend (<span className="font-mono text-sm">frontend/src/</span>)</SubHeading>
                        <div className="overflow-x-auto">
                            <table className="w-full text-left text-body-sm">
                                <thead>
                                    <tr className="border-b border-outline-variant/60 text-xs font-bold uppercase tracking-wider text-on-surface-variant">
                                        <th className="py-3 px-4">Camada</th>
                                        <th className="py-3 px-4">Descrição</th>
                                    </tr>
                                </thead>
                                <tbody className="divide-y divide-outline-variant/40">
                                    {[
                                        ['pages/', 'Dashboard, ImportData, IntelligentQuery, DatasetView, History, Logs, Settings, Login, Documentation'],
                                        ['components/', 'ConfirmDialog, Toast, Skeleton (reutilizáveis)'],
                                        ['layouts/', 'AppShell (sidebar + appbar + workspace selector)'],
                                        ['contexts/', 'AuthContext (JWT + workspaces), ThemeContext (claro/escuro)'],
                                        ['services/', 'api.ts (cliente Axios com interceptor de token Bearer)'],
                                    ].map(([layer, desc]) => (
                                        <tr key={layer} className="hover:bg-surface-variant/20">
                                            <td className="py-3 px-4 font-mono text-xs font-semibold text-on-surface">{layer}</td>
                                            <td className="py-3 px-4 text-on-surface-variant">{desc}</td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    </div>
                </section>

                {/* Stack Tecnológico */}
                <section id="stack" className="space-y-3">
                    <div className="flex items-center gap-2">
                        <span className="material-symbols-outlined text-primary">layers</span>
                        <h3 className="text-headline-sm font-bold text-on-surface">Stack Tecnológico</h3>
                    </div>
                    <div className="card p-6 space-y-4">
                        <div className="overflow-x-auto">
                            <table className="w-full text-left text-body-sm">
                                <thead>
                                    <tr className="border-b border-outline-variant/60 text-xs font-bold uppercase tracking-wider text-on-surface-variant">
                                        <th className="py-3 px-4">Camada</th>
                                        <th className="py-3 px-4">Tecnologias</th>
                                    </tr>
                                </thead>
                                <tbody className="divide-y divide-outline-variant/40">
                                    {[
                                        ['Backend', 'FastAPI · Uvicorn · SQLAlchemy (async) · aiosqlite · Pydantic · pandas · numpy'],
                                        ['IA / LLM', 'LangChain · ChatOpenAI (OpenRouter) · Pydantic Structured Output'],
                                        ['Autenticação', 'PyJWT · passlib · bcrypt'],
                                        ['Frontend', 'React 19 · Vite · TypeScript · Tailwind CSS · TanStack Query · Recharts · Axios · React Router'],
                                    ].map(([layer, tech]) => (
                                        <tr key={layer} className="hover:bg-surface-variant/20">
                                            <td className="py-3 px-4 font-semibold text-on-surface">{layer}</td>
                                            <td className="py-3 px-4 text-on-surface-variant">{tech}</td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    </div>
                </section>

                {/* Como Iniciar */}
                <section id="como-iniciar" className="space-y-3">
                    <div className="flex items-center gap-2">
                        <span className="material-symbols-outlined text-primary">play_circle</span>
                        <h3 className="text-headline-sm font-bold text-on-surface">Como Iniciar o Projeto</h3>
                    </div>

                    <div className="card p-6 space-y-4">
                        <SubHeading icon="checklist">Pré-requisitos</SubHeading>
                        <ul className="list-disc list-inside text-body-md text-on-surface-variant space-y-1">
                            <li>Python 3.10+</li>
                            <li>Node.js 18+ e npm</li>
                            <li>Uma chave de API <strong className="text-on-surface">OpenRouter</strong> (obrigatória para os agentes LLM)</li>
                        </ul>
                    </div>

                    <div className="card p-6 space-y-4">
                        <SubHeading icon="build">Configuração (primeira vez)</SubHeading>
                        <p className="text-body-sm font-bold text-on-surface-variant uppercase tracking-wider">1. Instale as dependências do backend</p>
                        <CodeBlock>{`cd backend
python -m venv venv
venv\\Scripts\\activate          # Windows
pip install -r requirements.txt`}</CodeBlock>
                        <p className="text-body-sm font-bold text-on-surface-variant uppercase tracking-wider">2. Configure a chave de API em <span className="font-mono">backend/.env</span></p>
                        <CodeBlock>{`OPENROUTER_API_KEY=sua_chave_aqui
OPENROUTER_MODEL=google/gemini-2.5-flash
SQLITE_DB=csv_insight.db
UPLOAD_DIR=uploads
MAX_UPLOAD_SIZE_MB=200
CORS_ORIGINS=http://localhost:5173`}</CodeBlock>
                        <p className="text-body-sm font-bold text-on-surface-variant uppercase tracking-wider">3. Instale as dependências do frontend</p>
                        <CodeBlock>{`cd frontend
npm install`}</CodeBlock>
                    </div>

                    <div className="card p-6 space-y-4">
                        <SubHeading icon="rocket_launch">Arranque (comando único)</SubHeading>
                        <p className="text-body-md text-on-surface-variant">Na raiz do projeto, execute:</p>
                        <CodeBlock>{`python start.py`}</CodeBlock>
                        <p className="text-body-md text-on-surface-variant">(alternativa: <span className="font-mono text-sm">npm start</span>)</p>
                        <p className="text-body-md text-on-surface-variant">O script orquestra automaticamente o <strong className="text-on-surface">backend FastAPI</strong> (Uvicorn, porta 8000) e o <strong className="text-on-surface">frontend React</strong> (Vite, porta 5173).</p>
                    </div>

                    <div className="card p-6 space-y-4">
                        <SubHeading icon="terminal">Arranque manual (serviços separados)</SubHeading>
                        <CodeBlock>{`# Terminal 1 — Backend
cd backend
venv\\Scripts\\activate
uvicorn app.main:app --reload --port 8000

# Terminal 2 — Frontend
cd frontend
npm run dev`}</CodeBlock>
                        <p className="text-body-sm text-on-surface-variant">
                            Arranques alternativos: <span className="font-mono text-xs">start.bat</span> (Windows Batch) ou <span className="font-mono text-xs">.\\start.ps1</span> (PowerShell).
                        </p>
                    </div>
                </section>

                {/* URLs */}
                <section id="urls" className="space-y-3">
                    <div className="flex items-center gap-2">
                        <span className="material-symbols-outlined text-primary">link</span>
                        <h3 className="text-headline-sm font-bold text-on-surface">URLs de Acesso</h3>
                    </div>
                    <div className="card p-6">
                        <div className="overflow-x-auto">
                            <table className="w-full text-left text-body-sm">
                                <thead>
                                    <tr className="border-b border-outline-variant/60 text-xs font-bold uppercase tracking-wider text-on-surface-variant">
                                        <th className="py-3 px-4">Serviço</th>
                                        <th className="py-3 px-4">URL</th>
                                    </tr>
                                </thead>
                                <tbody className="divide-y divide-outline-variant/40">
                                    {[
                                        ['Interface Frontend (UI)', 'http://localhost:5173'],
                                        ['API Backend', 'http://127.0.0.1:8000'],
                                        ['Documentação Swagger', 'http://127.0.0.1:8000/docs'],
                                        ['Health Check', 'http://127.0.0.1:8000/health'],
                                    ].map(([label, url]) => (
                                        <tr key={url} className="hover:bg-surface-variant/20">
                                            <td className="py-3 px-4 font-semibold text-on-surface">{label}</td>
                                            <td className="py-3 px-4">
                                                <a href={url} target="_blank" rel="noreferrer" className="text-primary hover:underline font-mono text-xs">
                                                    {url}
                                                </a>
                                            </td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    </div>
                </section>

                {/* Testes */}
                <section id="testes" className="space-y-3">
                    <div className="flex items-center gap-2">
                        <span className="material-symbols-outlined text-primary">fact_check</span>
                        <h3 className="text-headline-sm font-bold text-on-surface">Testes</h3>
                    </div>
                    <div className="card p-6 space-y-3">
                        <p className="text-body-md text-on-surface-variant">O backend inclui testes de regressão (pytest):</p>
                        <CodeBlock>{`cd backend
venv\\Scripts\\activate
python -m pytest tests -q`}</CodeBlock>
                    </div>
                </section>

                {/* Estrutura */}
                <section id="estrutura" className="space-y-3">
                    <div className="flex items-center gap-2">
                        <span className="material-symbols-outlined text-primary">folder</span>
                        <h3 className="text-headline-sm font-bold text-on-surface">Estrutura do Projeto</h3>
                    </div>
                    <div className="card p-6">
                        <CodeBlock>{`CSV Insight AI/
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
└── start.ps1                # Arranque (PowerShell)`}</CodeBlock>
                    </div>
                </section>

                {/* Observações */}
                <section id="observacoes" className="space-y-3">
                    <div className="flex items-center gap-2">
                        <span className="material-symbols-outlined text-primary">info</span>
                        <h3 className="text-headline-sm font-bold text-on-surface">Observações</h3>
                    </div>
                    <div className="card p-6">
                        <ul className="list-disc list-inside text-body-md text-on-surface-variant space-y-2">
                            <li>Todos os modelos LLM ativos são <strong className="text-on-surface">gratuitos</strong> via OpenRouter; o custo estimado é sempre <span className="font-mono text-xs">$0.00</span>.</li>
                            <li>As tabelas são criadas automaticamente no arranque (<span className="font-mono text-xs">create_tables</span> em <span className="font-mono text-xs">database.py</span>).</li>
                            <li>Os uploads ficam em <span className="font-mono text-xs">backend/uploads/</span> e são servidos estaticamente em <span className="font-mono text-xs">/uploads</span>.</li>
                            <li>As respostas às consultas são transmitidas via <strong className="text-on-surface">Server-Sent Events (SSE)</strong> para atualização em tempo real do chat.</li>
                            <li>A base de dados SQLite é criada em <span className="font-mono text-xs">backend/csv_insight.db</span> na primeira execução.</li>
                        </ul>
                    </div>
                </section>
            </div>
        </div>
    );
}

function FeatureCard({ icon, title, points }: { icon: string; title: string; points: string[] }) {
    return (
        <div className="card card-hover p-5 space-y-2">
            <div className="flex items-center gap-2">
                <span className="w-9 h-9 rounded-lg bg-primary/10 text-primary flex items-center justify-center shrink-0">
                    <span className="material-symbols-outlined text-lg">{icon}</span>
                </span>
                <h4 className="text-label-md font-bold text-on-surface">{title}</h4>
            </div>
            <ul className="list-disc list-inside text-body-sm text-on-surface-variant space-y-1">
                {points.map(p => <li key={p}>{p}</li>)}
            </ul>
        </div>
    );
}
