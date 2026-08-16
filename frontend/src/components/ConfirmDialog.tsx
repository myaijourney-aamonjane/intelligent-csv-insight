import React, { useEffect } from 'react';

interface ConfirmDialogProps {
    open: boolean;
    title: string;
    message: string;
    confirmLabel?: string;
    cancelLabel?: string;
    danger?: boolean;
    onConfirm: () => void;
    onCancel: () => void;
}

export function ConfirmDialog({
    open,
    title,
    message,
    confirmLabel = 'Confirmar',
    cancelLabel = 'Cancelar',
    danger = false,
    onConfirm,
    onCancel,
}: ConfirmDialogProps) {
    // Close on Escape
    useEffect(() => {
        if (!open) return;
        const handler = (e: KeyboardEvent) => { if (e.key === 'Escape') onCancel(); };
        window.addEventListener('keydown', handler);
        return () => window.removeEventListener('keydown', handler);
    }, [open, onCancel]);

    if (!open) return null;

    return (
        <div className="fixed inset-0 z-[9998] flex items-center justify-center">
            {/* Backdrop */}
            <div
                className="absolute inset-0 bg-black/50 backdrop-blur-sm"
                onClick={onCancel}
                aria-hidden="true"
            />

            {/* Dialog */}
            <div className="relative bg-surface rounded-2xl shadow-xl border border-outline-variant p-8 w-full max-w-md mx-4 animate-slide-up">
                {/* Icon */}
                <div className={`w-12 h-12 rounded-full flex items-center justify-center mb-4 ${danger ? 'bg-red-100 text-red-600' : 'bg-primary/10 text-primary'}`}>
                    <span className="material-symbols-outlined text-2xl">
                        {danger ? 'warning' : 'help'}
                    </span>
                </div>

                <h3 className="text-headline-sm font-bold text-on-surface mb-2">{title}</h3>
                <p className="text-body-md text-on-surface-variant mb-8">{message}</p>

                <div className="flex gap-3 justify-end">
                    <button
                        onClick={onCancel}
                        className="btn-secondary"
                    >
                        {cancelLabel}
                    </button>
                    <button
                        onClick={() => { onConfirm(); }}
                        className={danger
                            ? 'px-6 py-3 bg-red-600 text-white rounded-lg text-label-md font-bold hover:bg-red-700 transition-colors cursor-pointer'
                            : 'btn-primary'
                        }
                    >
                        {confirmLabel}
                    </button>
                </div>
            </div>
        </div>
    );
}
