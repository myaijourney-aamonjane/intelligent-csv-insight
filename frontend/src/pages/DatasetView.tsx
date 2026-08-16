import { useState } from 'react';
import { useParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { fetchDatasets, previewDataset, fetchDatasetRelations } from '../services/api';
import { SkeletonTableRows } from '../components/Skeleton';

export default function DatasetView() {
    const { id } = useParams<{ id: string }>();
    const [page, setPage] = useState(1);
    const [showRelations, setShowRelations] = useState(false);
    const pageSize = 50;

    const { data: datasets = [] } = useQuery({ queryKey: ['datasets'], queryFn: fetchDatasets });
    const activeDatasetId = id ? parseInt(id) : datasets[0]?.id;

    const { data: preview, isLoading } = useQuery({
        queryKey: ['preview', activeDatasetId, page],
        queryFn: () => previewDataset(activeDatasetId, page, pageSize),
        enabled: !!activeDatasetId,
    });

    const { data: relationsData, isLoading: relationsLoading } = useQuery({
        queryKey: ['relations', activeDatasetId],
        queryFn: () => fetchDatasetRelations(activeDatasetId),
        enabled: !!activeDatasetId && showRelations,
    });

    const activeDataset = datasets.find(d => d.id === activeDatasetId);
    const hasRelations = relationsData?.relations?.length > 0;

    return (
        <div className="space-y-6">
            <div className="page-header flex justify-between items-start">
                <div>
                    <h2 className="page-title">Dataset View</h2>
                    <p className="page-subtitle">Explorador de dados brutos com paginação e estatísticas.</p>
                </div>
            </div>

            {/* Dataset metadata + export buttons */}
            {activeDataset && (
                <div className="card p-6 flex flex-wrap items-center justify-between gap-4">
                    <div>
                        <h3 className="text-headline-sm font-bold text-on-surface">{activeDataset.name}</h3>
                        <p className="text-body-sm text-on-surface-variant">
                            {activeDataset.original_filename} · {(activeDataset.file_size_bytes / (1024 * 1024)).toFixed(2)} MB
                        </p>
                    </div>
                    <div className="flex flex-wrap items-center gap-4 text-label-sm font-bold text-on-surface-variant">
                        <span className="flex items-center gap-1">
                            <span className="material-symbols-outlined text-primary">analytics</span>
                            {activeDataset.row_count.toLocaleString()} Linhas
                        </span>
                        <span className="flex items-center gap-1">
                            <span className="material-symbols-outlined text-primary">view_week</span>
                            {activeDataset.col_count} Colunas
                        </span>
                        <button
                            onClick={() => setShowRelations(!showRelations)}
                            className={`btn-secondary py-1.5 px-3 text-xs flex items-center gap-1.5 ${hasRelations ? 'bg-primary/10 text-primary' : ''}`}
                        >
                            <span className="material-symbols-outlined text-sm">schema</span>
                            Relações entre Tabelas {relationsData?.table_count > 1 && `(${relationsData.table_count} tab.)`}
                        </button>
                        <a
                            href={`http://localhost:8000/api/datasets/${activeDataset.id}/export/pdf`}
                            target="_blank"
                            rel="noreferrer"
                            className="btn-primary py-1.5 px-3 text-xs flex items-center gap-1.5"
                        >
                            <span className="material-symbols-outlined text-sm">picture_as_pdf</span>
                            Relatório PDF Executivo
                        </a>
                        <a
                            href={`http://localhost:8000/api/datasets/${activeDataset.id}/export/excel`}
                            target="_blank"
                            rel="noreferrer"
                            className="btn-secondary py-1.5 px-3 text-xs flex items-center gap-1.5"
                        >
                            <span className="material-symbols-outlined text-sm">table_chart</span>
                            Excel Formatado
                        </a>
                        <a
                            href={`http://localhost:8000/api/datasets/${activeDataset.id}/export/csv`}
                            target="_blank"
                            rel="noreferrer"
                            className="btn-secondary py-1.5 px-3 text-xs flex items-center gap-1.5"
                        >
                            <span className="material-symbols-outlined text-sm">download</span>
                            CSV Bruto
                        </a>
                    </div>
                </div>
            )}

            {/* Relations Panel */}
            {showRelations && activeDatasetId && (
                <div className="card p-6">
                    <div className="flex items-center justify-between mb-4">
                        <div>
                            <h3 className="text-headline-sm font-bold text-on-surface">Relações entre Tabelas</h3>
                            <p className="text-body-sm text-on-surface-variant">
                                Ligações automáticas detetadas entre múltiplos CSVs (chaves primárias/estrangeiras)
                            </p>
                        </div>
                        <button
                            onClick={() => setShowRelations(false)}
                            className="btn-secondary py-1.5 px-3 text-xs"
                        >
                            <span className="material-symbols-outlined text-sm">close</span>
                            Fechar
                        </button>
                    </div>

                    {relationsLoading ? (
                        <div className="space-y-3">
                            {[1, 2, 3].map(i => (
                                <div key={i} className="flex items-center gap-4 p-4 border border-outline-variant rounded">
                                    <div className="h-4 rounded bg-surface-container-high animate-pulse w-1/3" />
                                    <div className="h-4 rounded bg-surface-container-high animate-pulse w-16" />
                                    <div className="h-4 rounded bg-surface-container-high animate-pulse w-1/4" />
                                </div>
                            ))}
                        </div>
                    ) : relationsData?.relations?.length > 0 ? (
                        <div className="space-y-4">
                            <div className="text-body-sm text-on-surface">
                                Dataset contém <strong>{relationsData.table_count}</strong> tabelas(s) com <strong>{relationsData.relations.length}</strong> relação(ões) detetada(s):
                            </div>
                            
                            <div className="grid grid-cols-1 gap-3">
                                {relationsData.relations.map((rel: any, idx: number) => (
                                    <div key={idx} className="p-4 border border-outline-variant rounded-lg bg-surface-container-low">
                                        <div className="flex flex-wrap items-center justify-between gap-3 mb-2">
                                            <div className="flex items-center gap-3">
                                                <div className="px-2 py-1 bg-primary/10 rounded text-label-sm font-bold text-primary">
                                                    <span className="material-symbols-outlined text-sm align-middle mr-1">link</span>
                                                    JOIN {idx + 1}
                                                </div>
                                                <div className={`px-2 py-1 rounded text-label-sm font-bold ${
                                                    rel.confidence === 'high' ? 'bg-green-100 text-green-800' :
                                                    rel.confidence === 'medium' ? 'bg-yellow-100 text-yellow-800' :
                                                    'bg-gray-100 text-gray-800'
                                                }`}>
                                                    {rel.confidence === 'high' ? 'Alta Confiança' :
                                                     rel.confidence === 'medium' ? 'Média Confiança' : 'Baixa Confiança'}
                                                </div>
                                            </div>
                                            <div className="text-label-sm text-on-surface-variant">
                                                {rel.match_type === 'exact_shared_column' ? 'Coluna Partilhada' : 'Chave Estrangeira'}
                                            </div>
                                        </div>
                                        
                                        <div className="flex items-center justify-center gap-4 py-3">
                                            <div className="text-center flex-1">
                                                <div className="px-4 py-2 bg-surface rounded border border-outline">
                                                    <div className="text-label-sm font-bold text-on-surface-variant">{rel.left_table}</div>
                                                    <div className="text-body-sm text-primary font-mono mt-1">{rel.left_key}</div>
                                                </div>
                                                <div className="text-label-xs text-on-surface-variant mt-1">Tabela de Origem</div>
                                            </div>
                                            
                                            <div className="text-center">
                                                <span className="material-symbols-outlined text-2xl text-primary">arrow_forward</span>
                                            </div>
                                            
                                            <div className="text-center flex-1">
                                                <div className="px-4 py-2 bg-surface rounded border border-outline">
                                                    <div className="text-label-sm font-bold text-on-surface-variant">{rel.right_table}</div>
                                                    <div className="text-body-sm text-primary font-mono mt-1">{rel.right_key}</div>
                                                </div>
                                                <div className="text-label-xs text-on-surface-variant mt-1">Tabela de Destino</div>
                                            </div>
                                        </div>
                                        
                                        {rel.description && (
                                            <div className="mt-3 p-3 bg-surface-container rounded text-body-sm text-on-surface">
                                                {rel.description}
                                            </div>
                                        )}
                                    </div>
                                ))}
                            </div>
                            
                            <div className="mt-4 p-4 bg-surface-container rounded border border-outline">
                                <div className="text-label-sm font-bold text-on-surface mb-2">Como funciona:</div>
                                <ul className="text-body-sm text-on-surface-variant space-y-1">
                                    <li className="flex items-start gap-2">
                                        <span className="material-symbols-outlined text-sm text-primary mt-0.5">check_circle</span>
                                        As relações permitem JOIN automático entre tabelas durante análises
                                    </li>
                                    <li className="flex items-start gap-2">
                                        <span className="material-symbols-outlined text-sm text-primary mt-0.5">check_circle</span>
                                        Perguntas em linguagem natural podem cruzar dados de múltiplas tabelas
                                    </li>
                                    <li className="flex items-start gap-2">
                                        <span className="material-symbols-outlined text-sm text-primary mt-0.5">check_circle</span>
                                        Nível de confiança baseado em sobreposição de valores e padrões de nomes
                                    </li>
                                </ul>
                            </div>
                        </div>
                    ) : relationsData?.table_count > 1 ? (
                        <div className="p-8 text-center border border-dashed border-outline-variant rounded">
                            <div className="w-16 h-16 rounded-full bg-surface-container-high flex items-center justify-center mx-auto mb-4">
                                <span className="material-symbols-outlined text-3xl text-on-surface-variant">link_off</span>
                            </div>
                            <h4 className="text-headline-sm font-bold text-on-surface mb-2">Nenhuma relação detetada</h4>
                            <p className="text-body-md text-on-surface-variant mb-4">
                                Foram encontradas {relationsData.table_count} tabelas, mas não foi possível detetar ligações automáticas.
                            </p>
                            <p className="text-body-sm text-on-surface-variant">
                                Sugestões: Verifique se as tabelas partilham nomes de colunas comuns ou padrões como `_id`.
                            </p>
                        </div>
                    ) : (
                        <div className="p-8 text-center border border-dashed border-outline-variant rounded">
                            <div className="w-16 h-16 rounded-full bg-surface-container-high flex items-center justify-center mx-auto mb-4">
                                <span className="material-symbols-outlined text-3xl text-on-surface-variant">table_chart</span>
                            </div>
                            <h4 className="text-headline-sm font-bold text-on-surface mb-2">Dataset de Tabela Única</h4>
                            <p className="text-body-md text-on-surface-variant">
                                Este dataset contém apenas uma tabela. Carregue múltiplos CSVs relacionados num ZIP para detetar relações.
                            </p>
                        </div>
                    )}
                </div>
            )}

            {/* No dataset available */}
            {!activeDatasetId && !isLoading && (
                <div className="card p-16 text-center space-y-3">
                    <div className="w-16 h-16 rounded-full bg-surface-container-high flex items-center justify-center mx-auto">
                        <span className="material-symbols-outlined text-3xl text-on-surface-variant">table_chart</span>
                    </div>
                    <h3 className="text-headline-sm font-bold text-on-surface">Nenhum dataset selecionado</h3>
                    <p className="text-body-md text-on-surface-variant">Importe um dataset para poder visualizar os seus dados.</p>
                </div>
            )}

            {/* Data Table */}
            {activeDatasetId && (
                <div className="card overflow-hidden flex flex-col">
                    {isLoading ? (
                        <div className="overflow-x-auto custom-scrollbar">
                            <table className="w-full text-left border-collapse">
                                <thead className="bg-surface-container-low border-b border-outline-variant">
                                    <tr>
                                        {Array.from({ length: 5 }).map((_, i) => (
                                            <th key={i} className="px-4 py-3">
                                                <div className="h-3 rounded bg-surface-container-high animate-pulse w-20" />
                                            </th>
                                        ))}
                                    </tr>
                                </thead>
                                <tbody className="divide-y divide-outline-variant">
                                    <SkeletonTableRows cols={5} rows={8} />
                                </tbody>
                            </table>
                        </div>
                    ) : !preview || preview.rows.length === 0 ? (
                        <div className="p-16 text-center text-on-surface-variant">Nenhum dado a apresentar.</div>
                    ) : (
                        <>
                            <div className="overflow-x-auto custom-scrollbar">
                                <table className="w-full text-left border-collapse">
                                    <thead className="bg-surface-container-low border-b border-outline-variant">
                                        <tr>
                                            {preview.columns.map((col, idx) => (
                                                <th key={idx} className="px-4 py-3 text-label-sm font-bold text-on-surface-variant whitespace-nowrap">
                                                    {col}
                                                </th>
                                            ))}
                                        </tr>
                                    </thead>
                                    <tbody className="divide-y divide-outline-variant">
                                        {preview.rows.map((row, rIdx) => (
                                            <tr key={rIdx} className="hover:bg-primary/5 transition-colors">
                                                {row.map((cell, cIdx) => (
                                                    <td key={cIdx} className="px-4 py-3 text-body-sm text-on-surface whitespace-nowrap">
                                                        {String(cell)}
                                                    </td>
                                                ))}
                                            </tr>
                                        ))}
                                    </tbody>
                                </table>
                            </div>

                            {/* Pagination footer */}
                            <div className="px-6 py-4 border-t border-outline-variant bg-surface flex items-center justify-between">
                                <span className="text-label-sm text-on-surface-variant">
                                    Página {preview.page} de {preview.total_pages} ({preview.total_rows.toLocaleString()} linhas no total)
                                </span>
                                <div className="flex items-center gap-2">
                                    <button
                                        onClick={() => setPage(p => Math.max(1, p - 1))}
                                        disabled={page === 1}
                                        className="btn-secondary py-1.5 px-3 text-sm disabled:opacity-30"
                                    >
                                        Anterior
                                    </button>
                                    <button
                                        onClick={() => setPage(p => Math.min(preview.total_pages, p + 1))}
                                        disabled={page >= preview.total_pages}
                                        className="btn-secondary py-1.5 px-3 text-sm disabled:opacity-30"
                                    >
                                        Seguinte
                                    </button>
                                </div>
                            </div>
                        </>
                    )}
                </div>
            )}
        </div>
    );
}