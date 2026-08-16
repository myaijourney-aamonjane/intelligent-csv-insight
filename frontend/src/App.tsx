import { ReactNode } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ThemeProvider } from './contexts/ThemeContext';
import { AuthProvider, useAuth } from './contexts/AuthContext';
import { ToastProvider } from './components/Toast';
import AppShell from './layouts/AppShell';

import Dashboard from './pages/Dashboard';
import ImportData from './pages/ImportData';
import IntelligentQuery from './pages/IntelligentQuery';
import DatasetView from './pages/DatasetView';
import History from './pages/History';
import Logs from './pages/Logs';
import Settings from './pages/Settings';
import Documentation from './pages/Documentation';
import Login from './pages/Login';

const queryClient = new QueryClient({
    defaultOptions: {
        queries: { refetchOnWindowFocus: false, retry: 1 },
    },
});

function ProtectedLayout({ children }: { children: ReactNode }) {
    const { token, isLoading } = useAuth();
    if (isLoading) {
        return (
            <div className="min-h-screen bg-surface flex items-center justify-center text-primary">
                <span className="material-symbols-outlined text-4xl animate-spin">progress_activity</span>
            </div>
        );
    }
    if (!token) {
        return <Navigate to="/login" replace />;
    }
    return <AppShell>{children}</AppShell>;
}

export default function App() {
    return (
        <QueryClientProvider client={queryClient}>
            <ThemeProvider>
                <AuthProvider>
                    <ToastProvider>
                        <BrowserRouter>
                            <Routes>
                                <Route path="/login" element={<Login />} />
                                <Route
                                    path="/*"
                                    element={
                                        <ProtectedLayout>
                                            <Routes>
                                                <Route path="/" element={<Dashboard />} />
                                                <Route path="/import" element={<ImportData />} />
                                                <Route path="/query" element={<IntelligentQuery />} />
                                                <Route path="/datasets" element={<DatasetView />} />
                                                <Route path="/datasets/:id" element={<DatasetView />} />
                                                <Route path="/history" element={<History />} />
                                                <Route path="/logs" element={<Logs />} />
                                                <Route path="/settings" element={<Settings />} />
                                                <Route path="/docs" element={<Documentation />} />
                                                <Route path="*" element={<Navigate to="/" replace />} />
                                            </Routes>
                                        </ProtectedLayout>
                                    }
                                />
                            </Routes>
                        </BrowserRouter>
                    </ToastProvider>
                </AuthProvider>
            </ThemeProvider>
        </QueryClientProvider>
    );
}

