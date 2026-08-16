import React, { createContext, useContext, useReducer, useCallback } from 'react';

// ─── Types ────────────────────────────────────────────────────────────────────
type ToastType = 'success' | 'error' | 'info';

interface Toast {
    id: number;
    type: ToastType;
    message: string;
}

type Action =
    | { type: 'ADD'; toast: Toast }
    | { type: 'REMOVE'; id: number };

interface ToastCtx {
    toast: (msg: string, type?: ToastType) => void;
}

// ─── Context ──────────────────────────────────────────────────────────────────
const ToastContext = createContext<ToastCtx>({ toast: () => { } });

let _nextId = 1;

function reducer(state: Toast[], action: Action): Toast[] {
    switch (action.type) {
        case 'ADD': return [...state, action.toast];
        case 'REMOVE': return state.filter(t => t.id !== action.id);
        default: return state;
    }
}

// ─── Icon map ─────────────────────────────────────────────────────────────────
const icons: Record<ToastType, string> = {
    success: 'check_circle',
    error: 'error',
    info: 'info',
};

const colors: Record<ToastType, string> = {
    success: 'bg-green-600 text-white',
    error: 'bg-red-600 text-white',
    info: 'bg-primary text-white',
};

// ─── Provider ─────────────────────────────────────────────────────────────────
export function ToastProvider({ children }: { children: React.ReactNode }) {
    const [toasts, dispatch] = useReducer(reducer, []);

    const toast = useCallback((message: string, type: ToastType = 'success') => {
        const id = _nextId++;
        dispatch({ type: 'ADD', toast: { id, type, message } });
        setTimeout(() => dispatch({ type: 'REMOVE', id }), 3500);
    }, []);

    return (
        <ToastContext.Provider value={{ toast }}>
            {children}

            {/* Fixed overlay */}
            <div className="fixed bottom-6 right-6 z-[9999] flex flex-col gap-3 pointer-events-none">
                {toasts.map(t => (
                    <div
                        key={t.id}
                        className={`
                            flex items-center gap-3 px-4 py-3 rounded-xl shadow-lg
                            text-label-md font-bold pointer-events-auto
                            animate-slide-up
                            ${colors[t.type]}
                        `}
                        style={{ minWidth: 280, maxWidth: 400 }}
                    >
                        <span className="material-symbols-outlined text-xl shrink-0">{icons[t.type]}</span>
                        <span className="flex-1">{t.message}</span>
                        <button
                            onClick={() => dispatch({ type: 'REMOVE', id: t.id })}
                            className="opacity-70 hover:opacity-100 transition-opacity"
                        >
                            <span className="material-symbols-outlined text-lg">close</span>
                        </button>
                    </div>
                ))}
            </div>
        </ToastContext.Provider>
    );
}

// ─── Hook ─────────────────────────────────────────────────────────────────────
export function useToast() {
    return useContext(ToastContext);
}
