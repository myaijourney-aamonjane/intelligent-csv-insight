import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { fetchHistory, deleteHistory, HistoryEntry } from '../services/api';
import { useToast } from '../components/Toast';
import { ConfirmDialog } from '../components/ConfirmDialog';
import { SkeletonHistoryRow } from '../components/Skeleton';

export default function History() {
    const navigate = useNavigate();
    const qc = useQueryClient();
    const { toast } = useToast();
    const [search, setSearch] = useState('');
    const [deleteId, setDeleteId] = useState<number | null>(null);

    const { data: history = [], isLoading } = useQuery({
        queryKey: ['history'],
        queryFn: () => fetchHistory(),
    });

    const deleteMut = useMutation({
        mutationFn: deleteHistory,
        onSuccess: () => {
            qc.invalidateQueries({ queryKey: ['history'] });
            toast('Entrada de histórico eliminada.', 'success');
        },
        onError: () => toast('Erro ao eliminar entrada.', 'error'),
    });

    const filtered = history.filter(h =>
        h.question.toLowerCase().includes(search.toLowerCase()) ||
        h.answer_summary.toLowerCase().includes(search.toLowerCase())
    );

    return (
        <div className="space-y-6">
            <div className="page-header flex justify-between items-start">
                <div>
                    <h2 className="page-title">Histórico de Consultas</h2>
                    <p className="page-subtitle">Gerencie e revise suas interações anteriores com os Agentes de IA.</p>
                </div>
                <div className="relative">
                    <span className="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-outline">search</span>
                    <input
                        type="text"
                        className="input pl-10 py-2 text-sm w-64 rounded-full"
                        placeholder="Pesquisar consultas..."
                        value={search}
                        onChange={e => setSearch(e.target.value)}
                    />
                </div>
            </div>

            {/* Skeleton */}
            {isLoading && (
                <div className="space-y-4">
                    {Array.from({ length: 5 }).map((_, i) => <SkeletonHistoryRow key={i} />)}
                </div>
            )}

            {/* Empty state */}
            {!isLoading && filtered.length === 0 && (
                <div className="card p-16 text-center space-y-3">
                    <div className="w-16 h-16 rounded-full bg-surface-container-high flex items-center justify-center mx-auto text-on-surface-variant">
                        <span className="material-symbols-outlined text-3xl">history</span>
                    </div>
                    <h3 className="text-headline-sm font-bold text-on-surface">
                        {search ? 'Sem resultados' : 'Nenhum histórico recente'}
                    </h3>
                    <p className="text-body-md text-on-surface-variant max-w-md mx-auto">
                        {search
                            ? `Não foram encontradas consultas com "${search}".`
                            : 'Ainda não realizou consultas. Comece uma nova conversa para ver o histórico aqui.'}
                    </p>
                </div>
            )}

            {/* List */}
            <div className="space-y-4">
                {filtered.map(item => (
                    <div
                        key={item.id}
                        className="card p-5 card-hover flex items-center justify-between gap-4 animate-fade-in"
                    >
                        <div className="flex items-start gap-4 flex-1 min-w-0">
                            <div className="w-10 h-10 rounded-xl bg-primary/10 text-primary flex items-center justify-center shrink-0">
                                <span className="material-symbols-outlined">query_stats</span>
                            </div>
                            <div className="min-w-0 space-y-1">
                                <h3 className="text-body-md font-bold text-on-surface leading-snug truncate">
                                    "{item.question}"
                                </h3>
                                <div className="flex items-center gap-4 text-label-sm text-on-surface-variant">
                                    <span className="flex items-center gap-1">
                                        <span className="material-symbols-outlined text-sm">event</span>
                                        {new Date(item.created_at).toLocaleDateString('pt-PT')}
                                    </span>
                                    <span className="flex items-center gap-1">
                                        <span className="material-symbols-outlined text-sm">timer</span>
                                        {(item.duration_ms / 1000).toFixed(1)}s
                                    </span>
                                    <span className="badge badge-primary">{item.response_type}</span>
                                </div>
                            </div>
                        </div>

                        <div className="flex items-center gap-2 shrink-0">
                            <button
                                onClick={() => navigate(`/query?session=${item.session_id}`)}
                                className="btn-ghost py-1.5 px-3 text-sm flex items-center gap-1"
                            >
                                <span className="material-symbols-outlined text-base">open_in_new</span>
                                Abrir
                            </button>
                            <button
                                onClick={() => setDeleteId(item.id)}
                                className="p-2 hover:bg-error/10 text-error rounded-lg transition-colors"
                                title="Eliminar"
                            >
                                <span className="material-symbols-outlined">delete</span>
                            </button>
                        </div>
                    </div>
                ))}
            </div>

            {/* Confirm Delete */}
            <ConfirmDialog
                open={deleteId !== null}
                title="Eliminar Entrada"
                message="Pretende remover esta entrada do histórico? A ação não pode ser desfeita."
                confirmLabel="Eliminar"
                danger
                onConfirm={() => {
                    if (deleteId !== null) deleteMut.mutate(deleteId);
                    setDeleteId(null);
                }}
                onCancel={() => setDeleteId(null)}
            />
        </div>
    );
}
