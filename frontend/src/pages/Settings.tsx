import { useEffect, useState } from 'react';
import {
    fetchAgentSettings,
    updateAgentSettings,
    fetchAgentMetrics,
    clearAgentMetrics,
    fetchAgentStatus,
    AgentSetting,
    FreeModel,
    AgentMetricsResponse,
    AgentStatusResponse,
    AgentStatusEntry,
} from '../services/api';
import { useToast } from '../components/Toast';

export default function Settings() {
    const [activeTab, setActiveTab] = useState<'models' | 'metrics' | 'status'>('models');

    // Models State
    const [agents, setAgents] = useState<AgentSetting[]>([]);
    const [availableModels, setAvailableModels] = useState<FreeModel[]>([]);
    const [loadingModels, setLoadingModels] = useState(true);
    const [savingModels, setSavingModels] = useState(false);

    // Metrics State
    const [metricsData, setMetricsData] = useState<AgentMetricsResponse | null>(null);
    const [loadingMetrics, setLoadingMetrics] = useState(false);
    const [clearingMetrics, setClearingMetrics] = useState(false);

    // Agent Status State
    const [agentStatus, setAgentStatus] = useState<AgentStatusResponse | null>(null);
    const [loadingStatus, setLoadingStatus] = useState(false);

    const { toast } = useToast();

    useEffect(() => {
        loadSettings();
        loadMetrics();
    }, []);

    const loadSettings = async () => {
        try {
            setLoadingModels(true);
            const res = await fetchAgentSettings();
            setAgents(res.agents);
            setAvailableModels(res.available_models);
        } catch (err: any) {
            toast('Erro ao carregar as configurações de modelos.', 'error');
        } finally {
            setLoadingModels(false);
        }
    };

    const loadMetrics = async () => {
        try {
            setLoadingMetrics(true);
            const data = await fetchAgentMetrics();
            setMetricsData(data);
        } catch (err: any) {
            toast('Erro ao carregar métricas de observabilidade.', 'error');
        } finally {
            setLoadingMetrics(false);
        }
    };

    const loadAgentStatus = async () => {
        try {
            setLoadingStatus(true);
            const data = await fetchAgentStatus();
            setAgentStatus(data);
        } catch (err: any) {
            toast('Erro ao carregar o estado dos agentes.', 'error');
        } finally {
            setLoadingStatus(false);
        }
    };

    const handleModelChange = (agentId: string, modelName: string) => {
        setAgents(prev =>
            prev.map(ag => (ag.id === agentId ? { ...ag, model_name: modelName } : ag))
        );
    };

    const handleSaveModels = async () => {
        try {
            setSavingModels(true);
            const payload = agents.map(ag => ({
                agent_name: ag.id,
                model_name: ag.model_name,
                temperature: ag.temperature,
                max_tokens: ag.max_tokens,
            }));
            await updateAgentSettings(payload);
            toast('Modelos atribuídos com sucesso aos agentes!', 'success');
        } catch (err: any) {
            toast('Erro ao salvar configurações.', 'error');
        } finally {
            setSavingModels(false);
        }
    };

    const handleClearMetrics = async () => {
        if (!window.confirm('Tem a certeza que deseja limpar todo o histórico de métricas dos agentes?')) return;
        try {
            setClearingMetrics(true);
            await clearAgentMetrics();
            toast('Histórico de métricas limpo com sucesso!', 'success');
            await loadMetrics();
        } catch (err: any) {
            toast('Erro ao limpar métricas.', 'error');
        } finally {
            setClearingMetrics(false);
        }
    };

    return (
        <div className="space-y-8 max-w-5xl">
            {/* Header & Tabs */}
            <div className="space-y-4">
                <div className="page-header flex flex-col md:flex-row md:items-center md:justify-between gap-4">
                    <div>
                        <h2 className="page-title">Definições & Observabilidade dos Agentes</h2>
                        <p className="page-subtitle">
                            Gerencie os modelos LLM atribuídos e monitorize a latência, consumo de tokens e métricas em tempo real.
                        </p>
                    </div>
                </div>

                {/* Tab Switcher */}
                <div className="flex border-b border-outline-variant/60 gap-4">
                    <button
                        onClick={() => setActiveTab('models')}
                        className={`py-3 px-4 text-body-medium font-bold flex items-center gap-2 border-b-2 transition-colors ${activeTab === 'models'
                                ? 'border-primary text-primary'
                                : 'border-transparent text-on-surface-variant hover:text-on-surface'
                            }`}
                    >
                        <span className="material-symbols-outlined text-xl">smart_toy</span>
                        Modelos de IA por Agente
                    </button>
                    <button
                        onClick={() => {
                            setActiveTab('metrics');
                            loadMetrics();
                        }}
                        className={`py-3 px-4 text-body-medium font-bold flex items-center gap-2 border-b-2 transition-colors ${activeTab === 'metrics'
                                ? 'border-primary text-primary'
                                : 'border-transparent text-on-surface-variant hover:text-on-surface'
                            }`}
                    >
                        <span className="material-symbols-outlined text-xl">analytics</span>
                        Métricas & Observabilidade
                    </button>
                    <button
                        onClick={() => {
                            setActiveTab('status');
                            loadAgentStatus();
                        }}
                        className={`py-3 px-4 text-body-medium font-bold flex items-center gap-2 border-b-2 transition-colors ${activeTab === 'status'
                                ? 'border-primary text-primary'
                                : 'border-transparent text-on-surface-variant hover:text-on-surface'
                            }`}
                    >
                        <span className="material-symbols-outlined text-xl">monitor_heart</span>
                        Estado dos Agentes
                    </button>
                </div>
            </div>

            {/* TAB 1: MODEL CONFIGURATION */}
            {activeTab === 'models' && (
                <div className="space-y-8">
                    <div className="flex justify-end">
                        <button
                            onClick={handleSaveModels}
                            disabled={savingModels || loadingModels}
                            className="btn-primary py-2.5 px-6 flex items-center gap-2"
                        >
                            <span className="material-symbols-outlined">{savingModels ? 'sync' : 'save'}</span>
                            {savingModels ? 'A salvar...' : 'Salvar Alterações'}
                        </button>
                    </div>

                    {loadingModels ? (
                        <div className="card p-8 text-center text-on-surface-variant animate-pulse">
                            <span className="material-symbols-outlined text-4xl mb-2 text-primary animate-spin">sync</span>
                            <p>Carregando agentes e catálogo de modelos...</p>
                        </div>
                    ) : (
                        <>
                            {/* Model Catalog Legend */}
                            <section className="card p-6 bg-surface-variant/30 border border-outline-variant/60 rounded-2xl">
                                <h3 className="text-label-lg font-bold text-on-surface flex items-center gap-2 mb-3">
                                    <span className="material-symbols-outlined text-primary">auto_awesome</span>
                                    Catálogo de LLMs Gratuitos Recomendados
                                </h3>
                                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
                                    {availableModels.map(m => (
                                        <div key={m.id} className="p-3 bg-surface rounded-xl border border-outline-variant/40 space-y-1">
                                            <div className="flex items-center justify-between">
                                                <span className="font-semibold text-body-sm text-on-surface">{m.name}</span>
                                                <span className="text-xs px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-600 font-medium">Grátis</span>
                                            </div>
                                            <p className="text-xs text-on-surface-variant line-clamp-2">{m.description}</p>
                                        </div>
                                    ))}
                                </div>
                            </section>

                            {/* Agents & Model Mapping */}
                            <section className="space-y-4">
                                <h3 className="text-headline-sm font-bold text-on-surface flex items-center gap-2">
                                    <span className="material-symbols-outlined text-primary">psychology</span>
                                    Configuração dos Agentes
                                </h3>

                                <div className="grid grid-cols-1 gap-4">
                                    {agents.map(ag => (
                                        <div
                                            key={ag.id}
                                            className="card p-6 flex flex-col md:flex-row items-start md:items-center justify-between gap-6 hover:shadow-md transition-shadow"
                                        >
                                            <div className="space-y-1 max-w-xl">
                                                <div className="flex items-center gap-3">
                                                    <span className="p-2 rounded-lg bg-primary/10 text-primary material-symbols-outlined">
                                                        psychology
                                                    </span>
                                                    <div>
                                                        <h4 className="text-headline-xs font-bold text-on-surface">{ag.name}</h4>
                                                        <span className="text-xs font-mono text-on-surface-variant opacity-70">ID: {ag.id}</span>
                                                    </div>
                                                </div>
                                                <p className="text-body-sm text-on-surface-variant pt-1">{ag.description}</p>
                                            </div>

                                            <div className="w-full md:w-80 space-y-2">
                                                <label className="text-xs font-bold uppercase tracking-wider text-on-surface-variant block">
                                                    Modelo Atribuído
                                                </label>
                                                <select
                                                    className="input w-full font-medium"
                                                    value={ag.model_name}
                                                    onChange={e => handleModelChange(ag.id, e.target.value)}
                                                >
                                                    {availableModels.map(m => (
                                                        <option key={m.id} value={m.id}>
                                                            {m.name}
                                                        </option>
                                                    ))}
                                                    {!availableModels.some(m => m.id === ag.model_name) && (
                                                        <option value={ag.model_name}>Personalizado ({ag.model_name})</option>
                                                    )}
                                                </select>
                                            </div>
                                        </div>
                                    ))}
                                </div>
                            </section>
                        </>
                    )}
                </div>
            )}

            {/* TAB 2: METRICS & OBSERVABILITY */}
            {activeTab === 'metrics' && (
                <div className="space-y-8">
                    <div className="flex items-center justify-between">
                        <h3 className="text-headline-sm font-bold text-on-surface flex items-center gap-2">
                            <span className="material-symbols-outlined text-primary">speed</span>
                            Painel de Métricas em Tempo Real
                        </h3>
                        <div className="flex items-center gap-3">
                            <button
                                onClick={loadMetrics}
                                disabled={loadingMetrics}
                                className="btn-secondary text-sm py-2 px-4 flex items-center gap-1.5"
                            >
                                <span className={`material-symbols-outlined text-base ${loadingMetrics ? 'animate-spin' : ''}`}>sync</span>
                                Atualizar
                            </button>
                            <button
                                onClick={handleClearMetrics}
                                disabled={clearingMetrics || !metricsData?.summary.total_executions}
                                className="px-4 py-2 rounded-xl text-sm font-medium text-rose-600 bg-rose-500/10 hover:bg-rose-500/20 transition-colors flex items-center gap-1.5 disabled:opacity-50"
                            >
                                <span className="material-symbols-outlined text-base">delete_sweep</span>
                                Limpar Registos
                            </button>
                        </div>
                    </div>

                    {loadingMetrics && !metricsData ? (
                        <div className="card p-8 text-center text-on-surface-variant animate-pulse">
                            <span className="material-symbols-outlined text-4xl mb-2 text-primary animate-spin">sync</span>
                            <p>Carregando telemetria e estatísticas dos agentes...</p>
                        </div>
                    ) : metricsData ? (
                        <>
                            {/* Key KPI Summary Cards */}
                            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                                {/* KPI 1: Latência Média */}
                                <div className="card p-5 border border-outline-variant/60 rounded-2xl flex items-center justify-between">
                                    <div className="space-y-1">
                                        <span className="text-xs uppercase font-bold text-on-surface-variant tracking-wider">
                                            Latência Média
                                        </span>
                                        <div className="text-headline-medium font-extrabold text-on-surface">
                                            {metricsData.summary.avg_latency_ms} <span className="text-sm font-normal text-on-surface-variant">ms</span>
                                        </div>
                                    </div>
                                    <span className="p-3 rounded-2xl bg-amber-500/10 text-amber-500 material-symbols-outlined text-2xl">
                                        bolt
                                    </span>
                                </div>

                                {/* KPI 2: Total Consultas */}
                                <div className="card p-5 border border-outline-variant/60 rounded-2xl flex items-center justify-between">
                                    <div className="space-y-1">
                                        <span className="text-xs uppercase font-bold text-on-surface-variant tracking-wider">
                                            Execuções Totais
                                        </span>
                                        <div className="text-headline-medium font-extrabold text-on-surface">
                                            {metricsData.summary.total_executions}
                                        </div>
                                    </div>
                                    <span className="p-3 rounded-2xl bg-primary/10 text-primary material-symbols-outlined text-2xl">
                                        query_stats
                                    </span>
                                </div>

                                {/* KPI 3: Cache Hit Rate */}
                                <div className="card p-5 border border-outline-variant/60 rounded-2xl flex items-center justify-between">
                                    <div className="space-y-1">
                                        <span className="text-xs uppercase font-bold text-on-surface-variant tracking-wider">
                                            Cache Hit Rate
                                        </span>
                                        <div className="text-headline-medium font-extrabold text-emerald-600">
                                            {metricsData.summary.cache_hit_rate}%
                                        </div>
                                    </div>
                                    <span className="p-3 rounded-2xl bg-emerald-500/10 text-emerald-600 material-symbols-outlined text-2xl">
                                        memory
                                    </span>
                                </div>

                                {/* KPI 4: Total Tokens & Cost */}
                                <div className="card p-5 border border-outline-variant/60 rounded-2xl flex items-center justify-between">
                                    <div className="space-y-1">
                                        <span className="text-xs uppercase font-bold text-on-surface-variant tracking-wider">
                                            Tokens & Custo Est.
                                        </span>
                                        <div className="text-headline-small font-extrabold text-on-surface">
                                            {metricsData.summary.total_tokens.toLocaleString()} <span className="text-xs font-semibold text-emerald-600">($0.00)</span>
                                        </div>
                                    </div>
                                    <span className="p-3 rounded-2xl bg-purple-500/10 text-purple-500 material-symbols-outlined text-2xl">
                                        token
                                    </span>
                                </div>
                            </div>

                            {/* Agent-by-Agent Performance Breakdown */}
                            <section className="card p-6 border border-outline-variant/60 rounded-2xl space-y-4">
                                <h4 className="text-label-lg font-bold text-on-surface flex items-center gap-2">
                                    <span className="material-symbols-outlined text-primary">insights</span>
                                    Desempenho por Agente (Latência & Consumo)
                                </h4>

                                {metricsData.agent_stats.length === 0 ? (
                                    <div className="text-center py-6 text-on-surface-variant text-body-sm">
                                        Ainda não existem registos diretos de execução de agentes. Faça uma pergunta no chat para recolher dados!
                                    </div>
                                ) : (
                                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                                        {metricsData.agent_stats.map(st => (
                                            <div key={st.agent_name} className="p-4 bg-surface rounded-xl border border-outline-variant/40 space-y-3">
                                                <div className="flex items-center justify-between">
                                                    <span className="font-bold text-on-surface text-body-medium">{st.agent_name}</span>
                                                    <span className="text-xs font-medium px-2 py-0.5 rounded-md bg-surface-variant text-on-surface-variant">
                                                        {st.execution_count} execuções
                                                    </span>
                                                </div>

                                                <div className="space-y-1">
                                                    <div className="flex justify-between text-xs text-on-surface-variant">
                                                        <span>Latência Média:</span>
                                                        <span className="font-bold text-on-surface">{st.avg_duration_ms} ms</span>
                                                    </div>
                                                    <div className="w-full bg-surface-variant h-2 rounded-full overflow-hidden">
                                                        <div
                                                            className="bg-primary h-full rounded-full"
                                                            style={{
                                                                width: `${Math.min(100, (st.avg_duration_ms / 2000) * 100)}%`,
                                                            }}
                                                        />
                                                    </div>
                                                </div>

                                                <div className="flex justify-between text-xs text-on-surface-variant pt-1 border-t border-outline-variant/30">
                                                    <span>Tokens Consumidos:</span>
                                                    <span className="font-semibold text-on-surface">{st.total_tokens.toLocaleString()}</span>
                                                </div>
                                            </div>
                                        ))}
                                    </div>
                                )}
                            </section>

                            {/* Recent Executions History Table */}
                            <section className="card p-6 border border-outline-variant/60 rounded-2xl space-y-4">
                                <h4 className="text-label-lg font-bold text-on-surface flex items-center gap-2">
                                    <span className="material-symbols-outlined text-primary">history</span>
                                    Últimas Execuções Registadas
                                </h4>

                                {metricsData.recent_logs.length === 0 ? (
                                    <div className="text-center py-6 text-on-surface-variant text-body-sm">
                                        Nenhum registo de execução encontrado no histórico.
                                    </div>
                                ) : (
                                    <div className="overflow-x-auto">
                                        <table className="w-full text-left text-body-sm">
                                            <thead>
                                                <tr className="border-b border-outline-variant/60 text-xs font-bold uppercase tracking-wider text-on-surface-variant">
                                                    <th className="py-3 px-4">Agente / Origem</th>
                                                    <th className="py-3 px-4">Latência</th>
                                                    <th className="py-3 px-4">Tokens (Prompt / Output)</th>
                                                    <th className="py-3 px-4">Estado Cache</th>
                                                    <th className="py-3 px-4">Data/Hora</th>
                                                </tr>
                                            </thead>
                                            <tbody className="divide-y divide-outline-variant/40">
                                                {metricsData.recent_logs.map(log => (
                                                    <tr key={log.id} className="hover:bg-surface-variant/20 transition-colors">
                                                        <td className="py-3 px-4 font-semibold text-on-surface">{log.agent_name}</td>
                                                        <td className="py-3 px-4 font-mono font-bold text-on-surface">{log.duration_ms} ms</td>
                                                        <td className="py-3 px-4 text-on-surface-variant">
                                                            {log.total_tokens ? (
                                                                <span>
                                                                    <strong className="text-on-surface">{log.total_tokens}</strong> ({log.prompt_tokens} / {log.completion_tokens})
                                                                </span>
                                                            ) : (
                                                                '-'
                                                            )}
                                                        </td>
                                                        <td className="py-3 px-4">
                                                            {log.was_cached ? (
                                                                <span className="px-2.5 py-1 rounded-full text-xs font-bold bg-emerald-500/10 text-emerald-600 flex items-center gap-1 w-max">
                                                                    <span className="material-symbols-outlined text-sm">memory</span> Cache Hit
                                                                </span>
                                                            ) : (
                                                                <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-blue-500/10 text-blue-600 flex items-center gap-1 w-max">
                                                                    <span className="material-symbols-outlined text-sm">auto_awesome</span> LLM Process
                                                                </span>
                                                            )}
                                                        </td>
                                                        <td className="py-3 px-4 text-xs text-on-surface-variant">
                                                            {log.created_at ? new Date(log.created_at).toLocaleString('pt-PT') : '-'}
                                                        </td>
                                                    </tr>
                                                ))}
                                            </tbody>
                                        </table>
                                    </div>
                                )}
                            </section>
                        </>
                    ) : null}
                </div>
            )}

            {/* TAB 3: AGENT STATUS */}
            {activeTab === 'status' && (
                <div className="space-y-8">
                    <div className="flex items-center justify-between">
                        <h3 className="text-headline-sm font-bold text-on-surface flex items-center gap-2">
                            <span className="material-symbols-outlined text-primary">monitor_heart</span>
                            Estado dos Agentes
                        </h3>
                        <div className="flex items-center gap-3">
                            {agentStatus && !agentStatus.api_key_configured && (
                                <span className="badge badge-warning">Sem chave de API OpenRouter</span>
                            )}
                            <button
                                onClick={loadAgentStatus}
                                disabled={loadingStatus}
                                className="btn-secondary text-sm py-2 px-4 flex items-center gap-1.5"
                            >
                                <span className={`material-symbols-outlined text-base ${loadingStatus ? 'animate-spin' : ''}`}>sync</span>
                                Atualizar
                            </button>
                        </div>
                    </div>

                    {loadingStatus && !agentStatus ? (
                        <div className="card p-8 text-center text-on-surface-variant animate-pulse">
                            <span className="material-symbols-outlined text-4xl mb-2 text-primary animate-spin">sync</span>
                            <p>Carregando o estado de saúde dos agentes...</p>
                        </div>
                    ) : agentStatus ? (
                        <section className="card overflow-hidden border border-outline-variant/60 rounded-2xl">
                            <div className="overflow-x-auto">
                                <table className="w-full text-left text-body-sm">
                                    <thead>
                                        <tr className="border-b border-outline-variant/60 text-xs font-bold uppercase tracking-wider text-on-surface-variant">
                                            <th className="py-3 px-4">Agente</th>
                                            <th className="py-3 px-4">Descrição</th>
                                            <th className="py-3 px-4">Estado</th>
                                            <th className="py-3 px-4">Modelo</th>
                                            <th className="py-3 px-4">Atividade (24h)</th>
                                            <th className="py-3 px-4">Motivo</th>
                                        </tr>
                                    </thead>
                                    <tbody className="divide-y divide-outline-variant/40">
                                        {agentStatus.agents.map(agent => (
                                            <AgentStatusRow key={agent.id} agent={agent} />
                                        ))}
                                    </tbody>
                                </table>
                            </div>
                        </section>
                    ) : (
                        <div className="card p-8 text-center text-on-surface-variant">
                            Não foi possível carregar o estado dos agentes.
                        </div>
                    )}
                </div>
            )}
        </div>
    );
}

// Status visual identity: dot + badge color + icon
const STATUS_STYLE: Record<string, { dot: string; badge: string; icon: string; iconColor: string }> = {
    online: { dot: 'bg-emerald-500', badge: 'bg-emerald-500/10 text-emerald-600', icon: 'check_circle', iconColor: 'text-emerald-600' },
    available: { dot: 'bg-blue-500', badge: 'bg-blue-500/10 text-blue-600', icon: 'schedule', iconColor: 'text-blue-600' },
    error: { dot: 'bg-red-500', badge: 'bg-red-500/10 text-red-600', icon: 'error', iconColor: 'text-red-600' },
    offline: { dot: 'bg-gray-400', badge: 'bg-gray-400/10 text-gray-500', icon: 'block', iconColor: 'text-gray-500' },
};

function AgentStatusRow({ agent }: { agent: AgentStatusEntry }) {
    const style = STATUS_STYLE[agent.status] || STATUS_STYLE.offline;
    return (
        <tr className="hover:bg-surface-variant/20 transition-colors">
            <td className="py-3 px-4">
                <div className="flex items-center gap-2 min-w-0">
                    <span className="w-2.5 h-2.5 rounded-full shrink-0 animate-pulse" style={{ background: style.dot }} />
                    <span className="font-bold text-on-surface truncate">{agent.name}</span>
                </div>
            </td>
            <td className="py-3 px-4 text-on-surface-variant max-w-xs truncate" title={agent.description}>{agent.description}</td>
            <td className="py-3 px-4">
                <span className={`px-2.5 py-1 rounded-full text-xs font-bold flex items-center gap-1 w-max ${style.badge}`}>
                    <span className="material-symbols-outlined text-sm">{style.icon}</span>
                    {agent.status_label}
                </span>
            </td>
            <td className="py-3 px-4 font-mono text-xs text-on-surface-variant max-w-[180px] truncate" title={agent.model_name}>
                {agent.is_llm ? agent.model_name : '—'}
            </td>
            <td className="py-3 px-4 text-xs text-on-surface-variant whitespace-nowrap">
                {agent.execution_count_24h > 0
                    ? `${agent.execution_count_24h} exec · ${agent.avg_duration_ms} ms`
                    : '—'}
            </td>
            <td className="py-3 px-4">
                <span className={`flex items-center gap-1 text-xs font-semibold ${style.iconColor}`} title={agent.reason}>
                    <span className="material-symbols-outlined text-sm">{style.icon}</span>
                    <span className="max-w-[220px] truncate">{agent.reason}</span>
                </span>
            </td>
        </tr>
    );
}

