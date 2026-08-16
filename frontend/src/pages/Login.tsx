import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';

export default function Login() {
    const [isRegister, setIsRegister] = useState(false);
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const [fullName, setFullName] = useState('');
    const [error, setError] = useState('');
    const [loading, setLoading] = useState(false);

    const { login, register } = useAuth();
    const navigate = useNavigate();

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setError('');
        setLoading(true);

        try {
            if (isRegister) {
                if (!fullName.trim()) {
                    setError('Por favor introduza o seu nome completo.');
                    setLoading(false);
                    return;
                }
                await register(email, password, fullName);
            } else {
                await login(email, password);
            }
            navigate('/');
        } catch (err: any) {
            setError(err.response?.data?.detail || 'Erro ao efetuar autenticação.');
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="min-h-screen bg-surface flex items-center justify-center p-4">
            <div className="card max-w-md w-full p-8 space-y-6 animate-fade-in shadow-2xl border-outline-variant/60">
                {/* Brand Header */}
                <div className="text-center space-y-2">
                    <div className="w-14 h-14 rounded-2xl bg-primary/10 text-primary flex items-center justify-center mx-auto mb-3">
                        <span className="material-symbols-outlined text-3xl">analytics</span>
                    </div>
                    <h2 className="text-headline-sm font-bold text-on-surface">CSV Insight AI</h2>
                    <p className="text-body-sm text-on-surface-variant">
                        {isRegister ? 'Crie a sua conta para aceder aos Workspaces' : 'Inicie sessão para gerir os seus datasets e análises'}
                    </p>
                </div>

                {/* Tab Switcher */}
                <div className="grid grid-cols-2 p-1 bg-surface-container-low rounded-xl text-label-md font-bold text-on-surface-variant">
                    <button
                        type="button"
                        onClick={() => { setIsRegister(false); setError(''); }}
                        className={`py-2 rounded-lg transition-all ${!isRegister ? 'bg-surface text-primary shadow-sm' : 'hover:text-on-surface'}`}
                    >
                        Entrar
                    </button>
                    <button
                        type="button"
                        onClick={() => { setIsRegister(true); setError(''); }}
                        className={`py-2 rounded-lg transition-all ${isRegister ? 'bg-surface text-primary shadow-sm' : 'hover:text-on-surface'}`}
                    >
                        Criar Conta
                    </button>
                </div>

                {/* Error Banner */}
                {error && (
                    <div className="p-3.5 rounded-xl bg-error-container/40 border border-error/30 text-error text-body-sm flex items-center gap-2">
                        <span className="material-symbols-outlined text-base">error</span>
                        <span>{error}</span>
                    </div>
                )}

                {/* Form */}
                <form onSubmit={handleSubmit} className="space-y-4">
                    {isRegister && (
                        <div className="space-y-1.5">
                            <label className="text-label-sm font-bold text-on-surface">Nome Completo</label>
                            <input
                                type="text"
                                className="input"
                                placeholder="ex: Maria Silva"
                                value={fullName}
                                onChange={e => setFullName(e.target.value)}
                                required
                            />
                        </div>
                    )}

                    <div className="space-y-1.5">
                        <label className="text-label-sm font-bold text-on-surface">Email</label>
                        <input
                            type="email"
                            className="input"
                            placeholder="utilizador@exemplo.com"
                            value={email}
                            onChange={e => setEmail(e.target.value)}
                            required
                        />
                    </div>

                    <div className="space-y-1.5">
                        <label className="text-label-sm font-bold text-on-surface">Palavra-passe</label>
                        <input
                            type="password"
                            className="input"
                            placeholder="••••••••"
                            value={password}
                            onChange={e => setPassword(e.target.value)}
                            required
                        />
                    </div>

                    <button
                        type="submit"
                        disabled={loading}
                        className="btn-primary w-full py-3 rounded-xl font-bold flex items-center justify-center gap-2 disabled:opacity-50 mt-2"
                    >
                        {loading ? (
                            <span className="material-symbols-outlined animate-spin">progress_activity</span>
                        ) : (
                            <>
                                <span>{isRegister ? 'Registar Conta' : 'Iniciar Sessão'}</span>
                                <span className="material-symbols-outlined text-base">arrow_forward</span>
                            </>
                        )}
                    </button>
                </form>
            </div>
        </div>
    );
}
