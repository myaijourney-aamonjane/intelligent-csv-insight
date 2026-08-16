import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { fetchDatasets, deleteDataset, Dataset } from '../services/api';
import { useToast } from '../components/Toast';
import { ConfirmDialog } from '../components/ConfirmDialog';
import { SkeletonStatCard, SkeletonDatasetRow } from '../components/Skeleton';

function StatCard({ icon, label, value, sub, color }: {
    icon: string; label: string; value: string | number; sub?: string; color: string;
}) {
    return (
        <div className="stat-card card-hover">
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

function DatasetRow({ dataset, onDelete }: { dataset: Dataset; onDelete: (id: number) => void }) {
    const navigate = useNavigate();
    const csvFiles = JSON.parse(dataset.csv_files || '[]') as string[];

    return (
        <div className="card card-hover p-5 flex items-center justify-between gap-4 animate-fade-in">
            <div className="flex items-center gap-4 flex-1 min-w-0">
                <div className="w-10 h-10 rounded-xl bg-primary/10 flex items-center justify-center shrink-0">
                    <span className="material-symbols-outlined text-primary">table_chart</span>
                </div>
                <div className="min-w-0">
                    <h3 className="text-label-md font-bold text-on-surface truncate">{dataset.name}</h3>
                    <p className="text-body-sm text-on-surface-variant">
                        {csvFiles.length} CSV · {dataset.row_count.toLocaleString()} linhas · {dataset.col_count} colunas
                    </p>
                </div>
            </div>
            <div className="flex items-center gap-2 shrink-0">
                <span className="badge badge-primary">{new Date(dataset.created_at).toLocaleDateString('pt-PT')}</span>
                <button onClick={() => navigate(`/query?dataset=${dataset.id}`)} className="btn-ghost text-sm py-1.5 px-3">
                    <span className="material-symbols-outlined text-base mr-1">chat</span>Consultar
                </button>
                <button onClick={() => navigate(`/datasets/${dataset.id}`)} className="p-2 hover:bg-surface-container-high rounded-lg transition-colors text-on-surface-variant" title="Ver dados">
                    <span className="material-symbols-outlined">open_in_new</span>
                </button>
                <button onClick={() => onDelete(dataset.id)} className="p-2 hover:bg-error/10 text-error rounded-lg transition-colors" title="Eliminar">
                    <span className="material-symbols-outlined">delete</span>
                </button>
            </div>
        </div>
    );
}

export default function Dashboard() {
    const navigate = useNavigate();
    const qc = useQueryClient();
    const { toast } = useToast();
    const [deleteId, setDeleteId] = useState<number | null>(null);

    const { data: datasets = [], isLoading } = useQuery({ queryKey: ['datasets'], queryFn: fetchDatasets });
    const deleteMut = useMutation({
        mutationFn: deleteDataset,
        onSuccess: () => {
            qc.invalidateQueries({ queryKey: ['datasets'] });
            toast('Dataset eliminado com sucesso.', 'success');
        },
        onError: () => toast('Erro ao eliminar dataset.', 'error'),
    });

    const totalRows = datasets.reduce((s, d) => s + d.row_count, 0);
    const lastUpdate = datasets[0] ? new Date(datasets[0].updated_at).toLocaleDateString('pt-PT') : '–';

    return (
        <div>
            <div className="page-header flex items-start justify-between">
                <div>
                    <h2 className="page-title">Dashboard</h2>
                    <p className="page-subtitle">Visão geral dos seus datasets e análises.</p>
                </div>
                <button onClick={() => navigate('/import')} className="btn-primary flex items-center gap-2">
                    <span className="material-symbols-outlined">add</span>
                    Novo Dataset
                </button>
            </div>

            {/* KPI Cards */}
            <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-6 mb-10">
                {isLoading ? (
                    Array.from({ length: 4 }).map((_, i) => <SkeletonStatCard key={i} />)
                ) : (
                    <>
                        <StatCard icon="dataset" label="Datasets Carregados" value={datasets.length} color="bg-primary/10 text-primary" />
                        <StatCard icon="description" label="Total de Ficheiros" value={datasets.length} color="bg-secondary/10 text-secondary" />
                        <StatCard icon="analytics" label="Total de Registos" value={totalRows.toLocaleString()} color="bg-tertiary/10 text-tertiary" />
                        <StatCard icon="update" label="Última Atualização" value={lastUpdate} color="bg-surface-container-high text-on-surface-variant" />
                    </>
                )}
            </div>

            {/* Datasets List */}
            <section>
                <h3 className="text-headline-sm font-bold text-on-surface mb-4">Datasets Recentes</h3>

                {isLoading && (
                    <div className="space-y-3">
                        {Array.from({ length: 3 }).map((_, i) => <SkeletonDatasetRow key={i} />)}
                    </div>
                )}

                {!isLoading && datasets.length === 0 && (
                    <div className="card p-16 flex flex-col items-center text-center gap-4">
                        <div className="w-16 h-16 rounded-2xl bg-surface-container-high flex items-center justify-center">
                            <span className="material-symbols-outlined text-3xl text-on-surface-variant">cloud_upload</span>
                        </div>
                        <div>
                            <h4 className="text-headline-sm font-bold text-on-surface">Nenhum dataset ainda</h4>
                            <p className="text-body-md text-on-surface-variant mt-1">Importe um ficheiro ZIP com CSVs para começar.</p>
                        </div>
                        <button onClick={() => navigate('/import')} className="btn-primary mt-2">
                            Importar Dados
                        </button>
                    </div>
                )}

                <div className="space-y-3">
                    {datasets.map(d => (
                        <DatasetRow key={d.id} dataset={d} onDelete={id => setDeleteId(id)} />
                    ))}
                </div>
            </section>

            {/* Confirm Delete Dialog */}
            <ConfirmDialog
                open={deleteId !== null}
                title="Eliminar Dataset"
                message="Tem a certeza que pretende eliminar este dataset? Esta ação é irreversível."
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
