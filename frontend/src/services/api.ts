import axios from 'axios';

const API = axios.create({
    baseURL: 'http://localhost:8000',
    headers: { 'Content-Type': 'application/json' },
});

// Interceptor to attach Authorization Bearer token
API.interceptors.request.use(config => {
    const token = localStorage.getItem('token');
    if (token) {
        config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
});

// ─── Auth & Workspace Types ───────────────────────────────────────────────────
export interface UserProfile {
    id: number;
    email: string;
    full_name: string;
}

export interface WorkspaceItem {
    id: number;
    name: string;
    description: string;
}

export interface AuthResponse {
    access_token: string;
    token_type: string;
    user: UserProfile;
    workspaces?: WorkspaceItem[];
    default_workspace_id?: number;
}

// ─── Types ────────────────────────────────────────────────────────────────────

export interface Dataset {
    id: number;
    name: string;
    original_filename: string;
    storage_path: string;
    row_count: number;
    col_count: number;
    file_size_bytes: number;
    csv_files: string;
    metadata_json: string;
    created_at: string;
    updated_at: string;
}

export interface ChatSession {
    id: number;
    dataset_id: number;
    title: string;
    created_at: string;
}

export interface Message {
    id: number;
    session_id: number;
    role: 'user' | 'assistant';
    content: string;
    response_type: string;
    chart_data: string | null;
    insights: string | null;
    created_at: string;
}

export interface HistoryEntry {
    id: number;
    session_id: number;
    question: string;
    answer_summary: string;
    response_type: string;
    duration_ms: number;
    created_at: string;
}

export interface UploadResponse {
    dataset_id: number;
    name: string;
    csv_files: string[];
    row_count: number;
    col_count: number;
    has_data_dictionary: boolean;
    message: string;
}

export interface DatasetPreview {
    columns: string[];
    rows: (string | number)[][];
    total_rows: number;
    page: number;
    page_size: number;
    total_pages: number;
}

// ─── Datasets ─────────────────────────────────────────────────────────────────
export const fetchDatasets = () => API.get<Dataset[]>('/api/datasets').then(r => r.data);
export const fetchDataset = (id: number) => API.get<Dataset>(`/api/datasets/${id}`).then(r => r.data);
export const deleteDataset = (id: number) => API.delete(`/api/datasets/${id}`).then(r => r.data);
export const previewDataset = (id: number, page = 1, pageSize = 50) =>
    API.get<DatasetPreview>(`/api/datasets/${id}/preview`, { params: { page, page_size: pageSize } }).then(r => r.data);

export const fetchDatasetRelations = (id: number) =>
    API.get<{ dataset_id: number; table_count: number; relations: any[] }>(`/api/datasets/${id}/relations`).then(r => r.data);

export const fetchSuggestedQuestions = (id: number, refresh = 0, session_id?: number) =>
    API.get<string[]>(`/api/datasets/${id}/suggested-questions`, { params: { refresh, session_id } }).then(r => r.data);


// Export Helpers
export const exportDatasetExcel = (id: number, filename = 'dataset.xlsx') => {
    window.open(`http://localhost:8000/api/datasets/${id}/export/excel`, '_blank');
};

export const exportDatasetCSV = (id: number) => {
    window.open(`http://localhost:8000/api/datasets/${id}/export/csv`, '_blank');
};

export const exportDatasetPDF = (id: number) => {
    window.open(`http://localhost:8000/api/datasets/${id}/export/pdf`, '_blank');
};

export const exportSessionPDF = (sessionId: number) => {
    window.open(`http://localhost:8000/api/chat/sessions/${sessionId}/export/pdf`, '_blank');
};


// ─── Upload ───────────────────────────────────────────────────────────────────
export const uploadZip = (file: File, onProgress?: (pct: number) => void) => {
    const fd = new FormData();
    fd.append('file', file);
    return API.post<UploadResponse>('/api/upload', fd, {
        headers: { 'Content-Type': 'multipart/form-data' },
        onUploadProgress: e => onProgress && e.total && onProgress(Math.round((e.loaded / e.total) * 100)),
    }).then(r => r.data);
};

// ─── Sessions ─────────────────────────────────────────────────────────────────
export const createSession = (dataset_id: number, title = 'Nova Consulta') =>
    API.post<ChatSession>('/api/sessions', { dataset_id, title }).then(r => r.data);
export const fetchMessages = (session_id: number) =>
    API.get<Message[]>(`/api/sessions/${session_id}/messages`).then(r => r.data);

// ─── History ──────────────────────────────────────────────────────────────────
export const fetchHistory = (limit = 50, offset = 0) =>
    API.get<HistoryEntry[]>('/api/history', { params: { limit, offset } }).then(r => r.data);
export const deleteHistory = (id: number) => API.delete(`/api/history/${id}`).then(r => r.data);
export const clearHistory = () => API.delete('/api/history').then(r => r.data);

export interface FreeModel {
    id: string;
    name: string;
    provider: string;
    description: string;
    is_free: boolean;
}

export interface AgentSetting {
    id: string;
    name: string;
    description: string;
    model_name: string;
    temperature: number;
    max_tokens: number;
}

export interface AgentSettingsResponse {
    agents: AgentSetting[];
    available_models: FreeModel[];
}

export interface AgentMetricSummary {
    total_executions: number;
    cache_hits: number;
    cache_hit_rate: number;
    total_tokens: number;
    total_cost_usd: number;
    avg_latency_ms: number;
}

export interface AgentStat {
    agent_name: string;
    execution_count: number;
    avg_duration_ms: number;
    total_tokens: number;
}

export interface AgentMetricLogEntry {
    id: number;
    agent_name: string;
    duration_ms: number;
    prompt_tokens: number;
    completion_tokens: number;
    total_tokens: number;
    estimated_cost_usd: number;
    was_cached: boolean;
    created_at: string;
}

export interface AgentMetricsResponse {
    summary: AgentMetricSummary;
    agent_stats: AgentStat[];
    recent_logs: AgentMetricLogEntry[];
}

// ─── Settings & Metrics ───────────────────────────────────────────────────────
export const fetchAgentSettings = () => API.get<AgentSettingsResponse>('/api/settings/agents').then(r => r.data);
export const updateAgentSettings = (settings: { agent_name: string; model_name: string; temperature: number; max_tokens: number }[]) =>
    API.post('/api/settings/agents', { settings }).then(r => r.data);

export const fetchAgentMetrics = () => API.get<AgentMetricsResponse>('/api/settings/metrics').then(r => r.data);
export const clearAgentMetrics = () => API.delete('/api/settings/metrics').then(r => r.data);

// ─── Agent Status ─────────────────────────────────────────────────────────────
export interface AgentStatusEntry {
    id: string;
    name: string;
    description: string;
    is_llm: boolean;
    model_name: string;
    status: 'online' | 'available' | 'error' | 'offline';
    status_label: string;
    reason: string;
    last_run_at: string | null;
    execution_count_24h: number;
    avg_duration_ms: number;
    error_count_24h: number;
}

export interface AgentStatusResponse {
    api_key_configured: boolean;
    agents: AgentStatusEntry[];
}

export const fetchAgentStatus = () => API.get<AgentStatusResponse>('/api/agents/status').then(r => r.data);

// ─── System Logs ─────────────────────────────────────────────────────────────
export interface SystemLogEntry {
    id: number;
    level: string;
    source: string;
    message: string;
    details: any | null;
    traceback: string | null;
    http_method: string | null;
    http_path: string | null;
    status_code: number | null;
    user_id: number | null;
    created_at: string | null;
}

export interface LogSummary {
    total: number;
    by_level: { SUCCESS: number; INFO: number; WARNING: number; ERROR: number; CRITICAL: number };
    last_24h: { total_events: number; errors: number; warnings: number; success: number; error_rate: number };
    daily_trend: Record<string, { SUCCESS: number; INFO: number; WARNING: number; ERROR: number; CRITICAL: number }>;
}

export interface LogInsight {
    source: string;
    level: string;
    count: number;
    last_message: string;
    last_at: string | null;
    recommendation: string;
}

export interface LogListResponse {
    items: SystemLogEntry[];
    total: number;
    page: number;
    page_size: number;
    total_pages: number;
}

export const fetchLogs = (params: { level?: string; source?: string; q?: string; from?: string; to?: string; page?: number; page_size?: number } = {}) =>
    API.get<LogListResponse>('/api/logs', { params }).then(r => r.data);

export const fetchLogSummary = () => API.get<LogSummary>('/api/logs/summary').then(r => r.data);

export const fetchLogInsights = () => API.get<{ top_insights: LogInsight[] }>('/api/logs/insights').then(r => r.data);

export const clearLogs = (params: { level?: string; from?: string; to?: string } = {}) =>
    API.delete<{ status: string; removed: number }>('/api/logs', { params }).then(r => r.data);

// ─── Auth & Workspaces API ───────────────────────────────────────────────────
export const loginUser = (payload: { email: string; password: string }) =>
    API.post<AuthResponse>('/api/auth/login', payload).then(r => r.data);


export const registerUser = (payload: { email: string; password: string; full_name: string }) =>
    API.post<AuthResponse>('/api/auth/register', payload).then(r => r.data);

export const fetchMe = () =>
    API.get<{ user: UserProfile; workspaces: WorkspaceItem[] }>('/api/auth/me').then(r => r.data);

export const fetchWorkspaces = () =>
    API.get<WorkspaceItem[]>('/api/workspaces').then(r => r.data);

export const createWorkspace = (payload: { name: string; description?: string }) =>
    API.post<WorkspaceItem>('/api/workspaces', payload).then(r => r.data);

export default API;

