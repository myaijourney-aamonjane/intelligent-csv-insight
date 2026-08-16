import { useState, useEffect, useRef, useCallback } from 'react';
import { useSearchParams, useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid } from 'recharts';
import { fetchDatasets, fetchMessages, fetchSuggestedQuestions, createSession, Dataset } from '../services/api';

interface InsightBlock {
    type?: string;
    title?: string;
    text?: string;
    columns?: string[];
    rows?: (string | number)[][];
    chart_data?: any;
    questions?: string[];
}

interface ChatMessage {
    id?: number;
    role: 'user' | 'assistant';
    content: string;
    response_type?: string;
    chart_data?: any;
    insights?: InsightBlock[];
    duration_ms?: number;
    isStreaming?: boolean;
}

export default function IntelligentQuery() {
    const [searchParams] = useSearchParams();
    const navigate = useNavigate();
    const datasetIdParam = searchParams.get('dataset');
    const sessionIdParam = searchParams.get('session');

    const { data: datasets = [] } = useQuery({ queryKey: ['datasets'], queryFn: fetchDatasets });
    const [selectedDatasetId, setSelectedDatasetId] = useState<number | null>(
        datasetIdParam ? parseInt(datasetIdParam) : null
    );
    const [sessionId, setSessionId] = useState<number | null>(
        sessionIdParam ? parseInt(sessionIdParam) : null
    );
    const [suggestedRefresh, setSuggestedRefresh] = useState(0);
    const [suggestedQuestions, setSuggestedQuestions] = useState<string[]>([]);
    const [suggestionsLoading, setSuggestionsLoading] = useState(false);

    const loadSuggestedQuestions = useCallback(async (datasetId: number, sessionId: number, refresh: number) => {
        setSuggestionsLoading(true);
        try {
            const qs = await fetchSuggestedQuestions(datasetId, refresh, sessionId);
            setSuggestedQuestions(qs);
        } catch {
            setSuggestedQuestions([]);
        } finally {
            setSuggestionsLoading(false);
        }
    }, []);

    useEffect(() => {
        if (selectedDatasetId && sessionId) {
            setSuggestedQuestions([]);
            loadSuggestedQuestions(selectedDatasetId, sessionId, suggestedRefresh);
        }
    }, [selectedDatasetId, sessionId, suggestedRefresh, loadSuggestedQuestions]);

    const handleRefreshSuggestions = () => {
        setSuggestedQuestions([]);
        setSuggestedRefresh(r => r + 1);
    };

    const [messages, setMessages] = useState<ChatMessage[]>([]);
    const [question, setQuestion] = useState('');
    const [loading, setLoading] = useState(false);
    const chatEndRef = useRef<HTMLDivElement>(null);

    // Auto-select first dataset if none selected
    useEffect(() => {
        if (!selectedDatasetId && datasets.length > 0) {
            setSelectedDatasetId(datasets[0].id);
        }
    }, [datasets, selectedDatasetId]);

    // Ensure session exists
    useEffect(() => {
        if (selectedDatasetId && !sessionId) {
            createSession(selectedDatasetId, 'Consulta Inteligente').then(s => setSessionId(s.id));
        }
    }, [selectedDatasetId, sessionId]);

    // Load existing messages when session changes
    useEffect(() => {
        if (sessionId) {
            fetchMessages(sessionId).then(msgs => {
                setMessages(
                    msgs.map(m => ({
                        id: m.id,
                        role: m.role as 'user' | 'assistant',
                        content: m.content,
                        response_type: m.response_type,
                        chart_data: m.chart_data ? JSON.parse(m.chart_data) : null,
                        insights: m.insights ? JSON.parse(m.insights) : undefined,
                    }))
                );
            });
        }
    }, [sessionId]);

    useEffect(() => {
        chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }, [messages]);

    const activeDataset: Dataset | undefined = datasets.find(d => d.id === selectedDatasetId);
    const csvFiles = activeDataset ? JSON.parse(activeDataset.csv_files || '[]') : [];

    const handleSend = async (qText?: string) => {
        const q = (qText || question).trim();
        if (!q || !sessionId || loading) return;

        setQuestion('');
        // Drop the asked question from the suggestion panel (session dedup).
        setSuggestedQuestions(prev => prev.filter(s => s.trim().toLowerCase() !== q.trim().toLowerCase()));
        setLoading(true);

        // Optimistically add user message
        setMessages(prev => [...prev, { role: 'user', content: q }]);

        // SSE Stream
        try {
            const resp = await fetch('http://localhost:8000/api/chat/stream', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ session_id: sessionId, question: q }),
            });

            const reader = resp.body?.getReader();
            const decoder = new TextDecoder();
            if (!reader) return;

            let assistantMsg: ChatMessage = {
                role: 'assistant',
                content: 'A analisar dados com os Agentes de IA...',
                isStreaming: true,
            };

            setMessages(prev => [...prev, assistantMsg]);

            while (true) {
                const { value, done } = await reader.read();
                if (done) break;
                const chunk = decoder.decode(value);
                const lines = chunk.split('\n');

                for (const line of lines) {
                    if (line.startsWith('data: ')) {
                        try {
                            const data = JSON.parse(line.replace('data: ', ''));
                            if (data.status === 'step') {
                                // Incremental progress: update the streaming placeholder bubble
                                setMessages(prev => {
                                    const last = prev[prev.length - 1];
                                    if (last && last.isStreaming && last.role === 'assistant') {
                                        return [...prev.slice(0, -1), { ...last, content: data.message || last.content }];
                                    }
                                    return prev;
                                });
                            } else if (data.status === 'done') {
                                setMessages(prev => [
                                    ...prev.slice(0, -1),
                                    {
                                        role: 'assistant',
                                        content: data.content,
                                        response_type: data.response_type,
                                        chart_data: data.chart_data,
                                        insights: data.insights,
                                        duration_ms: data.duration_ms,
                                        isStreaming: false,
                                    },
                                ]);
                            }
                        } catch { }
                    }
                }
            }
        } catch (err) {
            setMessages(prev => [
                ...prev.slice(0, -1),
                { role: 'assistant', content: 'Erro de ligação ao servidor de IA.', isStreaming: false },
            ]);
        } finally {
            setLoading(false);
        }
    };

    const renderChartData = (chart_data: any) => {
        if (!chart_data || !chart_data.data) return null;
        const { xKey, yKey, data } = chart_data;

        return (
            <div className="h-64 w-full mt-4 p-2 bg-white rounded-xl border border-outline-variant">
                <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={data}>
                        <CartesianGrid strokeDasharray="3 3" opacity={0.3} />
                        <XAxis dataKey={xKey} tick={{ fontSize: 12 }} />
                        <YAxis tick={{ fontSize: 12 }} />
                        <Tooltip />
                        <Bar dataKey={yKey} fill="#0050cb" radius={[4, 4, 0, 0]} />
                    </BarChart>
                </ResponsiveContainer>
            </div>
        );
    };

    const renderChart = (msg: ChatMessage) => renderChartData(msg.chart_data);

    const renderInsightTable = (block: InsightBlock) => {
        if (!block.columns || !block.rows) return null;
        return (
            <div className="overflow-x-auto mt-3 rounded-xl border border-outline-variant">
                <table className="w-full text-left text-xs">
                    <thead className="bg-primary/10 text-primary">
                        <tr>
                            {block.columns.map((c, i) => (
                                <th key={i} className="px-3 py-2 font-bold whitespace-nowrap">{c}</th>
                            ))}
                        </tr>
                    </thead>
                    <tbody>
                        {block.rows.map((row, ri) => (
                            <tr key={ri} className={ri % 2 ? 'bg-surface-container-low/40' : 'bg-white'}>
                                {row.map((cell, ci) => (
                                    <td key={ci} className="px-3 py-1.5 whitespace-nowrap">{String(cell ?? '-')}</td>
                                ))}
                            </tr>
                        ))}
                    </tbody>
                </table>
            </div>
        );
    };

    const renderInsightBlock = (block: InsightBlock, idx: number) => {
        const hasTable = block.columns && block.rows && block.rows.length > 0;
        const hasChart = block.chart_data && block.chart_data.data;
        const hasText = !!block.text;
        const hasQuestions = block.type === 'questions' && !!block.questions && block.questions.length > 0;

        if (hasQuestions) {
            return (
                <div key={idx} className="rounded-xl border border-primary/30 bg-primary/5 p-3 space-y-2">
                    <p className="text-label-sm font-bold text-primary flex items-center gap-1.5 mb-1">
                        <span className="material-symbols-outlined text-sm">help</span>
                        {block.title || 'Perguntas Sugeridas'}
                    </p>
                    <div className="space-y-1.5">
                        {block.questions!.map((q, qi) => (
                            <button
                                key={`${qi}-${q}`}
                                onClick={() => handleSend(q)}
                                disabled={loading}
                                className="w-full text-left px-3 py-2 rounded-lg border border-outline-variant text-body-sm
                                    hover:bg-primary/10 hover:border-primary/40 transition-all text-on-surface flex items-center justify-between group"
                                title="Enviar pergunta"
                            >
                                <span>{q}</span>
                                <span className="material-symbols-outlined text-base opacity-0 group-hover:opacity-100 text-primary transition-opacity">
                                    send
                                </span>
                            </button>
                        ))}
                    </div>
                </div>
            );
        }

        if (!hasTable && !hasChart && !hasText) return null;

        return (
            <div key={idx} className="rounded-xl border border-outline-variant/60 bg-surface-container-low/30 p-3">
                {block.title && (
                    <p className="text-label-sm font-bold text-secondary flex items-center gap-1.5 mb-1">
                        <span className="material-symbols-outlined text-sm">insights</span>
                        {block.title}
                    </p>
                )}
                {hasText && <p className="text-body-sm opacity-90 whitespace-pre-wrap">{block.text}</p>}
                {hasTable && renderInsightTable(block)}
                {hasChart && renderChartData(block.chart_data)}
            </div>
        );
    };

    return (
        <div className="grid grid-cols-12 gap-6 h-[calc(100vh-8rem)]">
            {/* Left Panel – Dataset Info & Suggested Questions */}
            <div className="col-span-12 lg:col-span-4 flex flex-col gap-6 overflow-y-auto custom-scrollbar">
                {/* Dataset Selector */}
                <div className="card p-6 space-y-4">
                    <label className="text-label-sm uppercase tracking-wider text-on-surface-variant font-bold">
                        Dataset Ativo
                    </label>
                    <select
                        className="input font-bold"
                        value={selectedDatasetId || ''}
                        onChange={e => {
                            const id = parseInt(e.target.value);
                            setSelectedDatasetId(id);
                            setSuggestedRefresh(0);
                            createSession(id, 'Consulta Inteligente').then(s => setSessionId(s.id));
                        }}
                    >
                        {datasets.map(d => (
                            <option key={d.id} value={d.id}>
                                {d.name} ({d.row_count.toLocaleString()} linhas)
                            </option>
                        ))}
                    </select>

                    {activeDataset && (
                        <>
                            <div className="space-y-2 text-body-sm border-t border-outline-variant pt-3">
                                <div className="flex justify-between">
                                    <span className="text-on-surface-variant">Arquivos CSV:</span>
                                    <span className="font-bold">{csvFiles.length}</span>
                                </div>
                                <div className="flex justify-between">
                                    <span className="text-on-surface-variant">Total de Linhas:</span>
                                    <span className="font-bold">{activeDataset.row_count.toLocaleString()}</span>
                                </div>
                                <div className="flex justify-between">
                                    <span className="text-on-surface-variant">Total de Colunas:</span>
                                    <span className="font-bold">{activeDataset.col_count}</span>
                                </div>
                            </div>
                            <button
                                onClick={() => navigate(`/datasets/${activeDataset.id}`)}
                                className="btn-secondary w-full py-2 text-sm flex items-center justify-center gap-2"
                                title="Abrir dataset na vista Dataset View"
                            >
                                <span className="material-symbols-outlined text-base">table_view</span>
                                Mostrar Dataset
                            </button>
                        </>
                    )}
                </div>

                {/* Suggested Questions */}
                <div className="card p-6 flex-1 flex flex-col gap-3">
                    <h3 className="text-label-sm uppercase tracking-wider text-on-surface-variant font-bold flex items-center gap-2">
                        <span className="material-symbols-outlined text-primary text-base">lightbulb</span>
                        Perguntas Sugeridas
                        <button
                            onClick={handleRefreshSuggestions}
                            disabled={!selectedDatasetId || suggestionsLoading}
                            title="Atualizar / recriar perguntas sugeridas"
                            className="ml-auto w-8 h-8 rounded-lg hover:bg-primary/10 text-on-surface-variant hover:text-primary flex items-center justify-center transition-colors disabled:opacity-40"
                        >
                            <span className={`material-symbols-outlined text-base ${suggestionsLoading ? 'animate-spin' : ''}`}>
                                {suggestionsLoading ? 'progress_activity' : 'refresh'}
                            </span>
                        </button>
                    </h3>
                    <div className="space-y-2 flex-1">
                        {suggestionsLoading ? (
                            <div className="space-y-2">
                                {Array.from({ length: 4 }).map((_, i) => (
                                    <div key={i} className="h-10 rounded-xl bg-surface-container-high/60 animate-pulse" />
                                ))}
                            </div>
                        ) : (
                            suggestedQuestions.map((sq, i) => (
                                <button
                                    key={`${i}-${sq}`}
                                    onClick={() => handleSend(sq)}
                                    disabled={loading}
                                    className="w-full text-left p-3 rounded-xl border border-outline-variant text-body-sm
                               hover:bg-primary/5 hover:border-primary/30 transition-all text-on-surface flex items-center justify-between group"
                                >
                                    <span>{sq}</span>
                                    <span className="material-symbols-outlined text-base opacity-0 group-hover:opacity-100 text-primary transition-opacity">
                                        send
                                    </span>
                                </button>
                            ))
                        )}
                    </div>
                </div>
            </div>

            {/* Right Panel – Conversational Chat */}
            <div className="col-span-12 lg:col-span-8 card flex flex-col h-full overflow-hidden">
                {/* Session Header with Export Actions */}
                <div className="px-6 py-3 border-b border-outline-variant bg-surface-container-low flex items-center justify-between">
                    <div className="flex items-center gap-2">
                        <span className="material-symbols-outlined text-primary text-xl">forum</span>
                        <h3 className="text-label-lg font-bold text-on-surface">Consulta Inteligente</h3>
                    </div>
                    <div className="flex items-center gap-3">
                        {sessionId && messages.length > 0 && (
                            <a
                                href={`http://localhost:8000/api/chat/sessions/${sessionId}/export/pdf`}
                                target="_blank"
                                rel="noreferrer"
                                className="btn-primary py-1 px-3 text-xs flex items-center gap-1.5"
                            >
                                <span className="material-symbols-outlined text-sm">picture_as_pdf</span>
                                Relatório PDF da Consulta
                            </a>
                        )}
                        {selectedDatasetId && (
                            <a
                                href={`http://localhost:8000/api/datasets/${selectedDatasetId}/export/excel`}
                                target="_blank"
                                rel="noreferrer"
                                className="btn-secondary py-1 px-3 text-xs flex items-center gap-1.5"
                            >
                                <span className="material-symbols-outlined text-sm">table_chart</span>
                                Excel Formatado
                            </a>
                        )}
                        {selectedDatasetId && (
                            <button
                                onClick={() => navigate(`/datasets/${selectedDatasetId}`)}
                                className="btn-secondary py-1 px-3 text-xs flex items-center gap-1.5"
                                title="Abrir dataset na vista Dataset View"
                            >
                                <span className="material-symbols-outlined text-sm">table_view</span>
                                Mostrar Dataset
                            </button>
                        )}
                    </div>
                </div>

                {/* Messages list */}
                <div className="flex-1 p-6 overflow-y-auto custom-scrollbar space-y-6">

                    {messages.length === 0 && (
                        <div className="h-full flex flex-col items-center justify-center text-center p-8 text-on-surface-variant">
                            <div className="w-16 h-16 rounded-full bg-secondary-container/20 text-secondary flex items-center justify-center mb-4">
                                <span className="material-symbols-outlined text-3xl">smart_toy</span>
                            </div>
                            <h3 className="text-headline-sm font-bold text-on-surface">Consulta Inteligente</h3>
                            <p className="text-body-md mt-1 max-w-md">
                                Faça perguntas em linguagem natural sobre o dataset selecionado. Os Agentes CrewAI responderão com texto, tabelas ou gráficos.
                            </p>
                        </div>
                    )}

                    {messages.map((m, idx) => (
                        <div
                            key={idx}
                            className={`flex gap-3 ${m.role === 'user' ? 'justify-end' : 'justify-start'} animate-fade-in`}
                        >
                            {m.role === 'assistant' && (
                                <div className="w-8 h-8 rounded-full bg-primary-container text-on-primary-container flex items-center justify-center shrink-0 mt-1">
                                    <span className="material-symbols-outlined text-base">smart_toy</span>
                                </div>
                            )}

                            <div className={`max-w-[85%] space-y-2 ${m.role === 'user' ? 'chat-bubble-user' : 'chat-bubble-ai'}`}>
                                <p className="text-body-md whitespace-pre-wrap flex items-center gap-2">
                                    {m.isStreaming && (
                                        <span className="material-symbols-outlined animate-spin text-primary text-base">progress_activity</span>
                                    )}
                                    {m.content}
                                </p>

                                {/* Chart rendering */}
                                {renderChart(m)}

                                {/* Automatic Insights */}
                                {m.insights && m.insights.length > 0 && (
                                    <div className="mt-3 pt-3 border-t border-outline-variant/40 space-y-2">
                                        <p className="text-label-sm font-bold text-secondary uppercase flex items-center gap-1">
                                            <span className="material-symbols-outlined text-sm">auto_awesome</span>
                                            Insights Automáticos:
                                        </p>
                                        {m.insights.map((ins, i) => renderInsightBlock(ins, i))}
                                    </div>
                                )}

                                {/* Response actions */}
                                {m.role === 'assistant' && !m.isStreaming && (
                                    <div className="flex items-center gap-3 pt-2 text-label-sm text-on-surface-variant">
                                        <button
                                            onClick={() => navigator.clipboard.writeText(m.content)}
                                            className="hover:text-primary flex items-center gap-1"
                                        >
                                            <span className="material-symbols-outlined text-sm">content_copy</span> Copiar
                                        </button>
                                        {m.duration_ms && <span>({(m.duration_ms / 1000).toFixed(1)}s)</span>}
                                    </div>
                                )}
                            </div>
                        </div>
                    ))}
                    <div ref={chatEndRef} />
                </div>

                {/* Input Bar */}
                <div className="p-4 border-t border-outline-variant bg-surface flex gap-3 items-center">
                    <input
                        type="text"
                        className="input rounded-full"
                        placeholder="Faça uma pergunta sobre os dados..."
                        value={question}
                        onChange={e => setQuestion(e.target.value)}
                        onKeyDown={e => e.key === 'Enter' && handleSend()}
                        disabled={loading}
                    />
                    <button
                        onClick={() => handleSend()}
                        disabled={loading || !question.trim()}
                        className="btn-primary rounded-full px-5 py-3 flex items-center gap-2 shrink-0 disabled:opacity-40"
                    >
                        {loading ? (
                            <span className="material-symbols-outlined animate-spin">progress_activity</span>
                        ) : (
                            <span className="material-symbols-outlined">send</span>
                        )}
                    </button>
                </div>
            </div>
        </div>
    );
}
