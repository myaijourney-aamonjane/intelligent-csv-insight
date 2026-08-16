import { useState, useCallback } from 'react';
import { useDropzone, FileRejection, Accept } from 'react-dropzone';
import { useNavigate } from 'react-router-dom';
import { uploadZip, createSession } from '../services/api';
import { useToast } from '../components/Toast';

const ACCEPT: Accept = { 'application/zip': ['.zip'] };

export default function ImportData() {
    const navigate = useNavigate();
    const { toast } = useToast();
    const [file, setFile] = useState<File | null>(null);
    const [progress, setProgress] = useState(0);
    const [uploading, setUploading] = useState(false);
    const [result, setResult] = useState<any>(null);
    const [error, setError] = useState<string | null>(null);

    const onDrop = useCallback((accepted: File[], rejected: FileRejection[]) => {
        if (rejected.length > 0) {
            setError('Apenas ficheiros .ZIP são aceites.');
            return;
        }
        if (accepted.length > 0) {
            setFile(accepted[0]);
            setError(null);
            setResult(null);
        }
    }, []);

    const { getRootProps, getInputProps, isDragActive } = useDropzone({
        accept: ACCEPT,
        maxFiles: 1,
        onDrop,
    });

    const handleUpload = async () => {
        if (!file) return;
        setUploading(true);
        setError(null);
        setProgress(10);
        try {
            const res = await uploadZip(file, p => setProgress(p));
            setResult(res);
            toast('Dataset importado com sucesso!', 'success');
        } catch (err: any) {
            const msg = (err as any).response?.data?.detail || 'Erro ao processar ficheiro ZIP.';
            setError(msg);
            toast(msg, 'error');
        } finally {
            setUploading(false);
        }
    };

    const handleStartQuery = async () => {
        if (!result) return;
        try {
            const sess = await createSession(result.dataset_id, `Consulta ${result.name}`);
            navigate(`/query?session=${sess.id}`);
        } catch (err) {
            navigate(`/query?dataset=${result.dataset_id}`);
        }
    };

    return (
        <div>
            <div className="page-header">
                <h2 className="page-title">Importação de Dados</h2>
                <p className="page-subtitle">Envie um ficheiro ZIP contendo um ou mais CSVs e um Data Dictionary.</p>
            </div>

            <div className="max-w-2xl mx-auto space-y-6">
                {/* Dropzone */}
                {!result && (
                    <div
                        {...getRootProps()}
                        className={`drop-zone ${isDragActive ? 'drop-zone-active' : ''} ${file ? 'border-primary bg-primary/5' : ''}`}
                    >
                        <input {...getInputProps()} />
                        <div className="w-16 h-16 rounded-2xl bg-primary/10 flex items-center justify-center mb-4 text-primary">
                            <span className="material-symbols-outlined text-3xl">upload_file</span>
                        </div>

                        {file ? (
                            <div className="space-y-1">
                                <p className="text-label-md font-bold text-on-surface">{file.name}</p>
                                <p className="text-body-sm text-on-surface-variant">{(file.size / (1024 * 1024)).toFixed(2)} MB</p>
                            </div>
                        ) : (
                            <div>
                                <p className="text-body-lg font-bold text-on-surface">Arraste um ficheiro .ZIP para aqui</p>
                                <p className="text-body-sm text-on-surface-variant mt-1">ou clique para selecionar do computador</p>
                                <p className="text-label-sm text-on-surface-variant opacity-60 mt-4">Aceita apenas .ZIP até 200 MB</p>
                            </div>
                        )}
                    </div>
                )}

                {/* Upload progress */}
                {uploading && (
                    <div className="card p-6 space-y-3 animate-fade-in">
                        <div className="flex justify-between text-label-sm font-bold text-on-surface">
                            <span>A processar com os Agentes de IA...</span>
                            <span>{progress}%</span>
                        </div>
                        <div className="w-full h-2 bg-surface-container-high rounded-full overflow-hidden">
                            <div className="h-full bg-primary transition-all duration-300 rounded-full" style={{ width: `${progress}%` }} />
                        </div>
                        <p className="text-body-sm text-on-surface-variant animate-pulse">
                            Upload Agent → Data Understanding Agent...
                        </p>
                    </div>
                )}

                {/* Error alert */}
                {error && (
                    <div className="p-4 bg-error-container text-on-error-container rounded-xl flex items-center gap-3">
                        <span className="material-symbols-outlined">error</span>
                        <span className="text-body-sm">{error}</span>
                    </div>
                )}

                {/* Action Button */}
                {file && !result && !uploading && (
                    <button onClick={handleUpload} className="btn-primary w-full py-4 text-body-lg">
                        Iniciar Processamento
                    </button>
                )}

                {/* Success state */}
                {result && (
                    <div className="card p-8 space-y-6 animate-slide-up border-primary/30">
                        <div className="flex items-center gap-4">
                            <div className="w-12 h-12 rounded-full bg-green-100 text-green-700 flex items-center justify-center">
                                <span className="material-symbols-outlined text-2xl">check_circle</span>
                            </div>
                            <div>
                                <h3 className="text-headline-sm font-bold text-on-surface">{result.name}</h3>
                                <p className="text-body-sm text-on-surface-variant">{result.message}</p>
                            </div>
                        </div>

                        {/* Checklist */}
                        <div className="space-y-2 border-t border-b border-outline-variant py-4">
                            <div className="flex items-center gap-3 text-body-md text-on-surface">
                                <span className="material-symbols-outlined text-green-600 text-xl">check</span>
                                <span>CSV identificado ({result.csv_files.join(', ')})</span>
                            </div>
                            <div className="flex items-center gap-3 text-body-md text-on-surface">
                                <span className="material-symbols-outlined text-green-600 text-xl">check</span>
                                <span>Dicionário de dados {result.has_data_dictionary ? 'encontrado e interpretado' : 'ausente (inferido)'}</span>
                            </div>
                            <div className="flex items-center gap-3 text-body-md text-on-surface">
                                <span className="material-symbols-outlined text-green-600 text-xl">check</span>
                                <span>{result.row_count.toLocaleString()} linhas e {result.col_count} colunas indexadas</span>
                            </div>
                        </div>

                        <button onClick={handleStartQuery} className="btn-primary w-full py-4 text-body-lg flex items-center justify-center gap-2">
                            <span className="material-symbols-outlined">chat</span>
                            Iniciar Consulta Inteligente
                        </button>
                    </div>
                )}
            </div>
        </div>
    );
}
