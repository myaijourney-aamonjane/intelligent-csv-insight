import React, { useState } from 'react';
import { NavLink, useNavigate, useLocation } from 'react-router-dom';
import { useTheme } from '../contexts/ThemeContext';
import { useAuth } from '../contexts/AuthContext';

const navItems = [
    { to: '/', icon: 'dashboard', label: 'Dashboard' },
    { to: '/import', icon: 'upload_file', label: 'Importar Dados' },
    { to: '/query', icon: 'chat', label: 'Consultas' },
    { to: '/history', icon: 'history', label: 'Histórico' },
    { to: '/logs', icon: 'terminal', label: 'Logs' },
    { to: '/datasets', icon: 'table_chart', label: 'Dataset View' },
    { to: '/settings', icon: 'settings', label: 'Configurações' },
    { to: '/docs', icon: 'menu_book', label: 'Documentação' },
];

const SIDEBAR_EXPANDED = 280;
const SIDEBAR_COLLAPSED = 72;

/** Maps a pathname to a human-readable page title */
function pageLabel(pathname: string): string {
    const map: Record<string, string> = {
        '/': 'Dashboard',
        '/import': 'Importar Dados',
        '/query': 'Consultas',
        '/history': 'Histórico',
        '/logs': 'Logs',
        '/datasets': 'Dataset View',
        '/settings': 'Configurações',
        '/docs': 'Documentação',
    };
    const base = '/' + pathname.split('/')[1];
    return map[base] ?? map['/'];
}

export default function AppShell({ children }: { children: React.ReactNode }) {
    const { theme, toggle } = useTheme();
    const { user, workspaces, activeWorkspace, selectWorkspace, createNewWorkspace, logout } = useAuth();
    const navigate = useNavigate();
    const location = useLocation();
    const [collapsed, setCollapsed] = useState(false);


    const sidebarW = collapsed ? SIDEBAR_COLLAPSED : SIDEBAR_EXPANDED;

    const handleNavClick = () => {
        if (window.innerWidth < 768) setCollapsed(true);
    };

    return (
        <div className="flex min-h-screen bg-background text-on-surface">

            {/* Backdrop overlay (mobile) */}
            {!collapsed && (
                <div
                    className="fixed inset-0 z-40 bg-black/40 backdrop-blur-sm md:hidden"
                    onClick={() => setCollapsed(true)}
                    aria-hidden="true"
                />
            )}

            {/* Sidebar */}
            <aside
                style={{ width: sidebarW }}
                className="fixed left-0 top-0 h-full bg-surface border-r border-outline-variant flex flex-col z-50 overflow-hidden transition-[width] duration-300 ease-in-out"
            >
                {/* Brand */}
                <div className="flex items-center gap-3 px-4 py-5 mb-2 min-w-0">
                    <img
                        src="/logo.png"
                        alt="CSV Insight AI"
                        className="w-8 h-8 rounded-lg object-cover shrink-0"
                        onError={e => { (e.target as HTMLImageElement).style.display = 'none'; }}
                    />
                    <div
                        className="flex-1 min-w-0 overflow-hidden transition-[opacity,max-width] duration-300"
                        style={{ maxWidth: collapsed ? 0 : 200, opacity: collapsed ? 0 : 1 }}
                    >
                        <h1 className="text-headline-sm font-bold text-on-surface whitespace-nowrap">CSV Insight AI</h1>
                        <p className="text-label-sm text-on-surface-variant opacity-70 whitespace-nowrap">Functional Sophistication</p>
                    </div>
                </div>

                {/* Nav */}
                <nav className="flex-1 space-y-1 px-2">
                    {navItems.map(({ to, icon, label }) => (
                        <NavLink
                            key={to}
                            to={to}
                            end={to === '/'}
                            onClick={handleNavClick}
                            title={collapsed ? label : undefined}
                            className={({ isActive }) =>
                                `sidebar-item !gap-3 ${isActive ? 'sidebar-item-active' : ''} ${collapsed ? '!justify-center !px-2' : ''}`
                            }
                        >
                            <span className="material-symbols-outlined shrink-0">{icon}</span>
                            <span
                                className="whitespace-nowrap overflow-hidden transition-[opacity,max-width] duration-300"
                                style={{ maxWidth: collapsed ? 0 : 160, opacity: collapsed ? 0 : 1 }}
                            >
                                {label}
                            </span>
                        </NavLink>
                    ))}
                </nav>

                {/* Bottom — theme toggle */}
                <div className="mt-auto border-t border-outline-variant pt-4 pb-4 space-y-1 px-2">
                    <button
                        onClick={toggle}
                        title={collapsed ? (theme === 'dark' ? 'Tema Claro' : 'Tema Escuro') : undefined}
                        className={`sidebar-item w-full !gap-3 ${collapsed ? '!justify-center !px-2' : ''}`}
                    >
                        <span className="material-symbols-outlined shrink-0">
                            {theme === 'dark' ? 'light_mode' : 'dark_mode'}
                        </span>
                        <span
                            className="whitespace-nowrap overflow-hidden transition-[opacity,max-width] duration-300"
                            style={{ maxWidth: collapsed ? 0 : 160, opacity: collapsed ? 0 : 1 }}
                        >
                            {theme === 'dark' ? 'Tema Claro' : 'Tema Escuro'}
                        </span>
                    </button>
                </div>
            </aside>

            {/* Main Content */}
            <div
                style={{ marginLeft: sidebarW }}
                className="flex-1 flex flex-col min-h-screen transition-[margin-left] duration-300 ease-in-out"
            >
                {/* Top AppBar */}
                <header className="sticky top-0 h-16 bg-surface border-b border-outline-variant flex items-center justify-between px-4 z-40">

                    {/* Left: hamburger + breadcrumb */}
                    <div className="flex items-center gap-3">
                        <button
                            onClick={() => setCollapsed(c => !c)}
                            className="sidebar-item !p-2 !rounded-lg shrink-0"
                            title={collapsed ? 'Expandir menu' : 'Recolher menu'}
                            aria-label={collapsed ? 'Expandir menu' : 'Recolher menu'}
                            aria-expanded={!collapsed}
                        >
                            <span className="material-symbols-outlined text-[22px]">
                                {collapsed ? 'menu' : 'menu_open'}
                            </span>
                        </button>

                        <div className="flex items-center gap-2 text-label-sm text-on-surface-variant">
                            <span className="hidden sm:inline">CSV Insight AI</span>
                            <span className="material-symbols-outlined text-base hidden sm:inline">chevron_right</span>
                            <span className="text-primary font-bold">
                                {pageLabel(location.pathname)}
                            </span>
                        </div>
                    </div>

                    {/* Right: workspace selector + user profile + actions */}
                    <div className="flex items-center gap-3 text-on-surface-variant">
                        {/* Workspace Selector */}
                        <div className="flex items-center gap-1.5 bg-surface-container-low px-3 py-1.5 rounded-xl border border-outline-variant text-label-sm font-bold">
                            <span className="material-symbols-outlined text-primary text-base">workspaces</span>
                            <select
                                className="bg-transparent font-bold text-on-surface outline-none cursor-pointer"
                                value={activeWorkspace?.id || ''}
                                onChange={e => {
                                    const matched = workspaces.find(w => w.id === Number(e.target.value));
                                    if (matched) selectWorkspace(matched);
                                }}
                            >
                                {workspaces.map(w => (
                                    <option key={w.id} value={w.id}>
                                        {w.name}
                                    </option>
                                ))}
                            </select>
                            <button
                                onClick={async () => {
                                    const name = prompt('Nome do novo Workspace:');
                                    if (name && name.trim()) {
                                        await createNewWorkspace(name.trim());
                                    }
                                }}
                                className="hover:text-primary p-0.5 rounded transition-colors"
                                title="Criar Novo Workspace"
                            >
                                <span className="material-symbols-outlined text-base">add_circle</span>
                            </button>
                        </div>

                        {/* User Profile & Logout */}
                        {user && (
                            <div className="flex items-center gap-2 border-l border-outline-variant pl-3">
                                <div className="w-8 h-8 rounded-full bg-primary/10 text-primary font-bold flex items-center justify-center text-xs">
                                    {user.full_name.charAt(0).toUpperCase()}
                                </div>
                                <span className="text-body-sm font-bold text-on-surface hidden md:inline">{user.full_name}</span>
                                <button
                                    onClick={logout}
                                    className="p-1.5 hover:text-error rounded-lg transition-colors"
                                    title="Sair da Conta"
                                >
                                    <span className="material-symbols-outlined text-lg">logout</span>
                                </button>
                            </div>
                        )}

                        <button
                            onClick={() => navigate('/import')}
                            className="btn-primary text-sm py-2 flex items-center gap-2"
                        >
                            <span className="material-symbols-outlined text-base">add</span>
                            <span className="hidden sm:inline">Novo Dataset</span>
                        </button>
                    </div>

                </header>

                {/* Page Content */}
                <main className="flex-1 p-8 max-w-[1200px] w-full mx-auto">
                    {children}
                </main>
            </div>
        </div>
    );
}
