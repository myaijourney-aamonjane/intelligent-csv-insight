import { useState, useEffect, useCallback } from 'react';
import {
    fetchLogs,
    fetchLogSummary,
    fetchLogInsights,
    clearLogs,
    SystemLogEntry,
    LogSummary,
    LogInsight,
} from '../services/api';
import { useToast } from '../components/Toast';
import { ConfirmDialog } from '../components/ConfirmDialog';
import { Skeleton } from '../components/Skeleton';

// Colored types: info-blue, success-green, warning-orange, error-red, critical-red
const LEVELS = ['SUCCESS', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'] as const;

const LEVEL_STYLES: Record<string, { badge: string; chip: string; icon: string }> = {
    SUCCESS: { badge: 'bg-emerald-500/10 text-emerald-600', chip: 'bg-emerald-500 text-white', icon: 'check_circle' },
    INFO: { badge: 'bg-blue-500/10 text-blue-600', chip: 'bg-blue-500 text-white', icon: 'info' },
    WARNING: { badge: 'bg-orange-500/10 text-orange-600', chip: 'bg-orange-500 text-white', icon: 'warning' },
    ERROR: { badge: 'bg-red-500/10 text-red-600', chip: 'bg-red-500 text-white', icon: 'error' },
    CRITICAL: { badge: 'bg-red-600/15 text-red-700', chip: 'bg-red-700 text-white', icon: 'dangerous' },
};

function LevelBadge({ level }: { level: string }) {
    const style = LEVEL_STYLES[level] || LEVEL_STYLES.INFO;
    return (
        <span className={`px-2.5 py-1 rounded-full text-xs font-bold flex items-center gap-1 w-max ${style.badge}`}>
            <span className="material-symbols-outlined text-sm">{style.icon}</span>
            {level}
        </span>
    );
}

function StatCard({ icon, label, value, sub, color }: {
    icon: string; label: string; value: string | number; sub?: string; color: string;
}) {
    return (
        <div className="stat-card">
            <div className={`w-12 h-12 rounded-xl flex items-center justify-center ${color}`}>
                <span className="material-symbols-outlined text-2xl">{icon}</span>
            </div>
            <div>
                <p className="text-label-sm text-on-surface-variant uppercase tracking-wider">{label}</p>
                <p className="text-headline-sm font-bold text-on-surface mt-0.5">{value}</p>
                {sub && <p className="text-body-sm text-on-surface-variant mt-0.5">{sub}</p>}
            </div>
        </div>
    );
}

export default function Logs() {
    const { toast } = useToast();

    // Data
    const [logs, setLogs] = useState<SystemLogEntry[]>([]);
    const [summary, setSummary] = useState<LogSummary | null>(null);
    const [insights, setInsights] = useState<LogInsight[]>([]);
    const [loadingLogs, setLoadingLogs] = useState(true);
    const [loadingSummary, setLoadingSummary] = useState(true);

    // Filters
    const [level, setLevel] = useState('');
    const [search, setSearch] = useState('');
    const [debouncedSearch, setDebouncedSearch] = useState('');
    const [dateFrom, setDateFrom] = useState('');
    const [dateTo, setDateTo] = useState('');
    const [page, setPage] = useState(1);
    const [totalPages, setTotalPages] = useState(1);
    const [totalItems, setTotalItems] = useState(0);
    const [showInsights, setShowInsights] = useState(false);
    const [expandedId, setExpandedId] = useState<number | null>(null);
    const [clearOpen, setClearOpen] = useState(false);
    const [clearing, setClearing] = useState(false);

    const PAGE_SIZE = 25;

    const activeFilters = useCallback(() => ({
        level: level || undefined,
        q: debouncedSearch || undefined,
        from: dateFrom || undefined,
        to: dateTo || undefined,
    }), [level, debouncedSearch, dateFrom, dateTo]);

    const loadAll = useCallback(async () => {
        setLoadingLogs(true);
        setLoadingSummary(true);
        try {
            const [logsRes, summaryRes, insightsRes] = await Promise.all([
                fetchLogs({ ...activeFilters(), page, page_size: PAGE_SIZE }),
                fetchLogSummary(),
                fetchLogInsights(),
            ]);
            setLogs(logsRes.items);
            setTotalPages(logsRes.total_pages);
            setTotalItems(logsRes.total);
            setSummary(summaryRes);
            setInsights(insightsRes.top_insights || []);
        } catch {
            toast('Erro ao carregar os logs do sistema.', 'error');
        } finally {
            setLoadingLogs(false);
            setLoadingSummary(false);
        }
    }, [activeFilters, page, toast]);

    useEffect(() => {
        loadAll();
    }, [loadAll]);

    // Debounce search input
    useEffect(() => {
        const t = setTimeout(() => setDebouncedSearch(search.trim()), 400);
        return () => clearTimeout(t);
    }, [search]);

    // Reset to page 1 whenever a filter changes
    useEffect(() => {
        setPage(1);
    }, [level, debouncedSearch, dateFrom, dateTo]);

    // Clamp page if it exceeds the available pages after a refresh
    useEffect(() => {
        if (page > totalPages && totalPages > 0) {
            setPage(totalPages);
        }
    }, [page, totalPages]);

    // Export to CSV (all matching logs, paginated internally)
    const handleExport = async () => {
        if (totalItems === 0) {
            toast('Sem registos para exportar.', 'info');
            return;
        }
        try {
            toast('A preparar exportação...', 'info');
            const first = await fetchLogs({ ...activeFilters(), page: 1, page_size: PAGE_SIZE });
            let all = [...first.items];
            for (let p = 2; p <= first.total_pages; p++) {
                const res = await fetchLogs({ ...activeFilters(), page: p, page_size: PAGE_SIZE });
                all = all.concat(res.items);
            }
            const headers = ['ID', 'Nível', 'Origem', 'Mensagem', 'Método HTTP', 'Caminho', 'Status', 'Data/Hora'];
            const rows = all.map(l => [
                l.id,
                l.level,
                `"${(l.source || '').replace(/"/g, '""')}"`,
                `"${(l.message || '').replace(/"/g, '""')}"`,
                l.http_method || '',
                `"${(l.http_path || '').replace(/"/g, '""')}"`,
                l.status_code ?? '',
                l.created_at ? new Date(l.created_at).toLocaleString('pt-PT') : '',
            ]);
            const csv = [headers.join(';'), ...rows.map(r => r.join(';'))].join('\r\n');
            const blob = new Blob(['\ufeff' + csv], { type: 'text/csv;charset=utf-8;' });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            const stamp = new Date().toISOString().slice(0, 10);
            a.href = url;
            a.download = `logs_${stamp}.csv`;
            a.click();
            URL.revokeObjectURL(url);
            toast(`Exportados ${all.length} registos para CSV.`, 'success');
        } catch {
            toast('Erro ao exportar os logs.', 'error');
        }
    };

    const handleClear = async () => {
        try {
            setClearing(true);
            const res = await clearLogs({ level: level || undefined, from: dateFrom || undefined, to: dateTo || undefined });
            toast(`${res.removed} registos removidos.`, 'success');
            setClearOpen(false);
            await loadAll();
        } catch {
            toast('Erro ao limpar os logs.', 'error');
        } finally {
            setClearing(false);
        }
    };

    const total = summary?.total ?? 0;
    const byLevel = summary?.by_level ?? { SUCCESS: 0, INFO: 0, WARNING: 0, ERROR: 0, CRITICAL: 0 };
    const last24 = summary?.last_24h ?? { total_events: 0, errors: 0, warnings: 0, success: 0, error_rate: 0 };
    const hasFilter = level || search || dateFrom || dateTo;

    return (
        <div className="space-y-6">
            {/* Header */}
            <div className="page-header flex flex-col md:flex-row md:items-center md:justify-between gap-4">
                <div>
                    <h2 className="page-title flex items-center gap-2">
                        <span className="material-symbols-outlined text-primary">terminal</span>
                        Logs do Sistema
                    </h2>
                    <p className="page-subtitle">
                        Auditoria, monitorização e diagnóstico de eventos, erros e recomendações da plataforma.
                    </p>
                </div>
                <div className="flex items-center gap-3">
                    <button
                        onClick={handleExport}
                        disabled={totalItems === 0}
                        className="btn-secondary text-sm py-2 px-4 flex items-center gap-1.5"
                    >
                        <span className="material-symbols-outlined text-base">download</span>
                        Exportar
                    </button>
                    <button
                        onClick={loadAll}
                        disabled={loadingLogs || loadingSummary}
                        className="btn-secondary text-sm py-2 px-4 flex items-center gap-1.5"
                    >
                        <span className={`material-symbols-outlined text-base ${loadingLogs ? 'animate-spin' : ''}`}>sync</span>
                        Atualizar
                    </button>
                    <button
                        onClick={() => setClearOpen(true)}
                        disabled={total === 0}
                        className="px-4 py-2 rounded-xl text-sm font-medium text-rose-600 bg-rose-500/10 hover:bg-rose-500/20 transition-colors flex items-center gap-1.5 disabled:opacity-50"
                    >
                        <span className="material-symbols-outlined text-base">delete_sweep</span>
                        Limpar
                    </button>
                </div>
            </div>

            {/* KPI Summary */}
            {loadingSummary ? (
                <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-5 gap-6">
                    {Array.from({ length: 5 }).map((_, i) => <SkeletonStatCardSkeleton key={i} />)}
                </div>
            ) : (
                <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-5 gap-6">
                    <StatCard icon="description" label="Total de Eventos" value={total.toLocaleString()} color="bg-primary/10 text-primary" />
                    <StatCard icon="check_circle" label="Sucessos" value={byLevel.SUCCESS.toLocaleString()} sub={`+${last24.success} últimas 24h`} color="bg-emerald-500/10 text-emerald-600" />
                    <StatCard icon="info" label="Info" value={byLevel.INFO.toLocaleString()} color="bg-blue-500/10 text-blue-600" />
                    <StatCard icon="warning" label="Avisos" value={byLevel.WARNING.toLocaleString()} sub={`+${last24.warnings} últimas 24h`} color="bg-orange-500/10 text-orange-600" />
                    <StatCard icon="error" label="Erros" value={(byLevel.ERROR + byLevel.CRITICAL).toLocaleString()} sub={`+${last24.errors} últimas 24h`} color="bg-red-500/10 text-red-600" />
                </div>
            )}

            {/* Insights / Recommendations */}
            <section className="card p-6 space-y-4">
                <div className="flex items-center justify-between">
                    <h3 className="text-label-lg font-bold text-on-surface flex items-center gap-2">
                        <span className="material-symbols-outlined text-primary">insights</span>
                        Insights de Diagnóstico & Recomendações
                    </h3>
                    <button
                        onClick={() => setShowInsights(s => !s)}
                        disabled={insights.length === 0}
                        className="btn-ghost text-sm"
                    >
                        {showInsights ? 'Ocultar' : 'Mostrar'} ({insights.length})
                    </button>
                </div>

                {insights.length === 0 ? (
                    <p className="text-body-sm text-on-surface-variant">
                        Sem erros críticos registados. Continue a explorar a plataforma — quando surgirem falhas, aqui encontrará recomendações acionáveis.
                    </p>
                ) : showInsights && (
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        {insights.map((ins, i) => (
                            <div key={`${ins.source}-${i}`} className="p-4 bg-surface rounded-xl border border-outline-variant/40 space-y-2">
                                <div className="flex items-center justify-between gap-2">
                                    <span className="font-bold text-on-surface text-body-sm font-mono truncate">{ins.source}</span>
                                    <LevelBadge level={ins.level} />
                                </div>
                                <p className="text-xs text-on-surface-variant line-clamp-2">{ins.last_message}</p>
                                <div className="flex items-center justify-between text-xs pt-2 border-t border-outline-variant/30">
                                    <span className="text-on-surface-variant font-semibold">
                                        {ins.count}x {ins.last_at ? `· ${new Date(ins.last_at).toLocaleString('pt-PT')}` : ''}
                                    </span>
                                </div>
                                <p className="text-xs bg-primary/5 border border-primary/10 rounded-lg p-2 text-on-surface-variant">
                                    <span className="font-bold text-primary">Recomendação: </span>{ins.recommendation}
                                </p>
                            </div>
                        ))}
                    </div>
                )}
            </section>

            {/* Filters */}
            <div className="card p-4 space-y-4">
                <div className="flex flex-col md:flex-row md:items-center gap-3">
                    <div className="relative flex-1">
                        <span className="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-outline">search</span>
                        <input
                            type="text"
                            className="input pl-10 py-2 text-sm rounded-xl"
                            placeholder="Pesquisar mensagem / traceback..."
                            value={search}
                            onChange={e => setSearch(e.target.value)}
                        />
                    </div>

                    {/* Date range */}
                    <div className="flex items-center gap-2">
                        <span className="material-symbols-outlined text-outline">calendar_month</span>
                        <input
                            type="date"
                            className="input py-2 text-sm rounded-xl w-[150px]"
                            value={dateFrom}
                            max={dateTo || undefined}
                            onChange={e => setDateFrom(e.target.value)}
                        />
                        <span className="text-on-surface-variant text-sm">até</span>
                        <input
                            type="date"
                            className="input py-2 text-sm rounded-xl w-[150px]"
                            value={dateTo}
                            min={dateFrom || undefined}
                            onChange={e => setDateTo(e.target.value)}
                        />
                    </div>
                </div>

                {/* Type chips with colors */}
                <div className="flex flex-wrap items-center gap-2">
                    <span className="text-label-sm font-bold text-on-surface-variant uppercase tracking-wider mr-1">Tipo:</span>
                    <button
                        onClick={() => setLevel('')}
                        className={`px-3 py-1.5 rounded-full text-xs font-bold transition-colors ${level === ''
                            ? 'bg-primary-container text-on-primary-container'
                            : 'bg-surface-container-low text-on-surface-variant hover:bg-surface-container-high'
                        }`}
                    >
                        Todos
                    </button>
                    {LEVELS.map(lv => {
                        const style = LEVEL_STYLES[lv];
                        const active = level === lv;
                        return (
                            <button
                                key={lv}
                                onClick={() => setLevel(active ? '' : lv)}
                                title={lv}
                                className={`px-3 py-1.5 rounded-full text-xs font-bold flex items-center gap-1.5 transition-all ${active
                                    ? `${style.chip} shadow-sm scale-105`
                                    : `${style.badge} hover:opacity-80`
                                }`}
                            >
                                <span className="material-symbols-outlined text-sm">{style.icon}</span>
                                {lv}
                            </button>
                        );
                    })}
                    {hasFilter && (
                        <button
                            onClick={() => { setLevel(''); setSearch(''); setDateFrom(''); setDateTo(''); }}
                            className="text-xs font-bold text-primary hover:underline ml-auto flex items-center gap-1"
                        >
                            <span className="material-symbols-outlined text-sm">filter_alt_off</span>
                            Limpar filtros
                        </button>
                    )}
                </div>
            </div>

            {/* Logs Table */}
            <div className="card overflow-hidden">
                {loadingLogs ? (
                    <div className="p-6 space-y-3">
                        {Array.from({ length: 6 }).map((_, i) => <Skeleton key={i} className="h-10 w-full" />)}
                    </div>
                ) : logs.length === 0 ? (
                    <div className="p-16 text-center space-y-3">
                        <div className="w-16 h-16 rounded-full bg-surface-container-high flex items-center justify-center mx-auto text-on-surface-variant">
                            <span className="material-symbols-outlined text-3xl">{hasFilter ? 'search_off' : 'check_circle'}</span>
                        </div>
                        <h3 className="text-headline-sm font-bold text-on-surface">
                            {hasFilter ? 'Sem resultados' : 'Nenhum log registado'}
                        </h3>
                        <p className="text-body-md text-on-surface-variant max-w-md mx-auto">
                            {hasFilter
                                ? 'Não foram encontrados registos com os filtros atuais.'
                                : 'Ainda não existem eventos registados. As operações da plataforma aparecerão aqui automaticamente.'}
                        </p>
                    </div>
                ) : (
                    <>
                    <div className="overflow-x-auto">
                        <table className="w-full text-left text-body-sm">
                            <thead>
                                <tr className="border-b border-outline-variant text-xs font-bold uppercase tracking-wider text-on-surface-variant">
                                    <th className="py-3 px-4">Nível</th>
                                    <th className="py-3 px-4">Origem</th>
                                    <th className="py-3 px-4">Mensagem</th>
                                    <th className="py-3 px-4">HTTP</th>
                                    <th className="py-3 px-4">Data/Hora</th>
                                    <th className="py-3 px-4"></th>
                                </tr>
                            </thead>
                            <tbody className="divide-y divide-outline-variant/40">
                                {logs.map(log => (
                                    <FragmentRow key={log.id} log={log} expanded={expandedId === log.id} onToggle={() => setExpandedId(expandedId === log.id ? null : log.id)} />
                                ))}
                            </tbody>
                        </table>
                    </div>

                    {/* Pagination footer */}
                    {totalItems > 0 && (
                        <div className="px-6 py-4 border-t border-outline-variant bg-surface flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
                            <span className="text-label-sm text-on-surface-variant">
                                {totalItems === 0
                                    ? 'Sem registos'
                                    : `${((page - 1) * PAGE_SIZE) + 1}–${Math.min(page * PAGE_SIZE, totalItems)} de ${totalItems.toLocaleString()} registos`}
                            </span>
                            <div className="flex items-center gap-2">
                                <button
                                    onClick={() => setPage(p => Math.max(1, p - 1))}
                                    disabled={page === 1}
                                    className="btn-secondary py-1.5 px-3 text-sm disabled:opacity-30"
                                >
                                    Anterior
                                </button>
                                <span className="text-label-sm text-on-surface-variant px-2">
                                    Página {page} de {totalPages}
                                </span>
                                <button
                                    onClick={() => setPage(p => Math.min(totalPages, p + 1))}
                                    disabled={page >= totalPages}
                                    className="btn-secondary py-1.5 px-3 text-sm disabled:opacity-30"
                                >
                                    Seguinte
                                </button>
                            </div>
                        </div>
                    )}
                    </>
                )}
            </div>

            {/* Confirm Clear */}
            <ConfirmDialog
                open={clearOpen}
                title="Limpar Logs"
                message={level
                    ? `Pretende eliminar todos os registos de nível "${level}"${dateFrom || dateTo ? ' no período selecionado' : ''}? A ação não pode ser desfeita.`
                    : dateFrom || dateTo
                        ? 'Pretende eliminar os registos do período selecionado? A ação não pode ser desfeita.'
                        : 'Pretende eliminar todo o histórico de logs do sistema? A ação não pode ser desfeita.'}
                confirmLabel="Limpar"
                danger
                onConfirm={handleClear}
                onCancel={() => setClearOpen(false)}
            />
        </div>
    );
}

function FragmentRow({ log, expanded, onToggle }: { log: SystemLogEntry; expanded: boolean; onToggle: () => void }) {
    return (
        <>
            <tr className="hover:bg-surface-variant/20 transition-colors cursor-pointer" onClick={onToggle}>
                <td className="py-3 px-4"><LevelBadge level={log.level} /></td>
                <td className="py-3 px-4 font-mono font-semibold text-on-surface text-xs">{log.source}</td>
                <td className="py-3 px-4 text-on-surface-variant max-w-md truncate">{log.message}</td>
                <td className="py-3 px-4 text-xs text-on-surface-variant">
                    {log.http_method ? (
                        <span className="flex items-center gap-1">
                            <span className="font-bold text-on-surface">{log.http_method}</span>
                            <span className="font-mono">{log.http_path}</span>
                        </span>
                    ) : (
                        '-'
                    )}
                </td>
                <td className="py-3 px-4 text-xs text-on-surface-variant whitespace-nowrap">
                    {log.created_at ? new Date(log.created_at).toLocaleString('pt-PT') : '-'}
                </td>
                <td className="py-3 px-4">
                    <span className="material-symbols-outlined text-base text-on-surface-variant">
                        {expanded ? 'expand_less' : 'expand_more'}
                    </span>
                </td>
            </tr>
            {expanded && (
                <tr>
                    <td colSpan={6} className="py-4 px-6 bg-surface-container-low/40">
                        <div className="space-y-3 text-xs">
                            <div>
                                <p className="font-bold text-on-surface uppercase tracking-wider mb-1">Mensagem Completa</p>
                                <pre className="whitespace-pre-wrap bg-surface rounded-lg border border-outline-variant p-3 font-mono text-on-surface">{log.message}</pre>
                            </div>
                            {log.details && (
                                <div>
                                    <p className="font-bold text-on-surface uppercase tracking-wider mb-1">Detalhes</p>
                                    <pre className="whitespace-pre-wrap bg-surface rounded-lg border border-outline-variant p-3 font-mono text-on-surface">
                                        {typeof log.details === 'string' ? log.details : JSON.stringify(log.details, null, 2)}
                                    </pre>
                                </div>
                            )}
                            {log.traceback && (
                                <div>
                                    <p className="font-bold text-on-surface uppercase tracking-wider mb-1">Traceback</p>
                                    <pre className="whitespace-pre-wrap bg-surface rounded-lg border border-red-200 p-3 font-mono text-red-700 max-h-64 overflow-y-auto">{log.traceback}</pre>
                                </div>
                            )}
                            {log.status_code && (
                                <div className="flex items-center gap-2 text-on-surface-variant">
                                    <span className="font-bold text-on-surface">Status:</span>
                                    <span className={`font-mono font-bold ${log.status_code >= 500 ? 'text-red-600' : log.status_code >= 400 ? 'text-orange-600' : 'text-emerald-600'}`}>{log.status_code}</span>
                                    {log.user_id && <><span>·</span><span>User ID: {log.user_id}</span></>}
                                </div>
                            )}
                        </div>
                    </td>
                </tr>
            )}
        </>
    );
}

function SkeletonStatCardSkeleton() {
    return (
        <div className="stat-card">
            <Skeleton className="w-12 h-12 rounded-xl" />
            <div className="space-y-2">
                <Skeleton className="h-3 w-24" />
                <Skeleton className="h-6 w-16" />
            </div>
        </div>
    );
}
