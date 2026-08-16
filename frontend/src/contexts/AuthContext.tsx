import { createContext, useContext, useState, useEffect, ReactNode } from 'react';
import { UserProfile, WorkspaceItem, loginUser, registerUser, fetchMe, fetchWorkspaces, createWorkspace } from '../services/api';

interface AuthContextType {
    user: UserProfile | null;
    token: string | null;
    workspaces: WorkspaceItem[];
    activeWorkspace: WorkspaceItem | null;
    isLoading: boolean;
    login: (email: string, password: string) => Promise<void>;
    register: (email: string, password: string, fullName: string) => Promise<void>;
    logout: () => void;
    selectWorkspace: (ws: WorkspaceItem) => void;
    createNewWorkspace: (name: string, description?: string) => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
    const [token, setToken] = useState<string | null>(localStorage.getItem('token'));
    const [user, setUser] = useState<UserProfile | null>(null);
    const [workspaces, setWorkspaces] = useState<WorkspaceItem[]>([]);
    const [activeWorkspace, setActiveWorkspace] = useState<WorkspaceItem | null>(null);
    const [isLoading, setIsLoading] = useState<boolean>(true);

    // Initial auth check
    useEffect(() => {
        if (token) {
            fetchMe()
                .then(data => {
                    setUser(data.user);
                    setWorkspaces(data.workspaces || []);
                    if (data.workspaces && data.workspaces.length > 0) {
                        const savedWsId = localStorage.getItem('activeWorkspaceId');
                        const matched = data.workspaces.find(w => w.id === Number(savedWsId));
                        setActiveWorkspace(matched || data.workspaces[0]);
                    }
                })
                .catch(() => {
                    localStorage.removeItem('token');
                    setToken(null);
                    setUser(null);
                })
                .finally(() => setIsLoading(false));
        } else {
            setIsLoading(false);
        }
    }, [token]);

    const login = async (email: string, password: string) => {

        const resp = await loginUser({ email, password });
        localStorage.setItem('token', resp.access_token);
        setToken(resp.access_token);
        setUser(resp.user);
        const wsList = resp.workspaces || [];
        setWorkspaces(wsList);
        if (wsList.length > 0) {
            setActiveWorkspace(wsList[0]);
            localStorage.setItem('activeWorkspaceId', String(wsList[0].id));
        }
    };

    const register = async (email: string, password: string, fullName: string) => {
        const resp = await registerUser({ email, password, full_name: fullName });
        localStorage.setItem('token', resp.access_token);
        setToken(resp.access_token);
        setUser(resp.user);
        // Refresh me to get default workspace
        const me = await fetchMe();
        setWorkspaces(me.workspaces);
        if (me.workspaces.length > 0) {
            setActiveWorkspace(me.workspaces[0]);
            localStorage.setItem('activeWorkspaceId', String(me.workspaces[0].id));
        }
    };

    const logout = () => {
        localStorage.removeItem('token');
        localStorage.removeItem('activeWorkspaceId');
        setToken(null);
        setUser(null);
        setWorkspaces([]);
        setActiveWorkspace(null);
    };

    const selectWorkspace = (ws: WorkspaceItem) => {
        setActiveWorkspace(ws);
        localStorage.setItem('activeWorkspaceId', String(ws.id));
    };

    const createNewWorkspace = async (name: string, description?: string) => {
        const newWs = await createWorkspace({ name, description });
        setWorkspaces(prev => [...prev, newWs]);
        selectWorkspace(newWs);
    };

    return (
        <AuthContext.Provider
            value={{
                user,
                token,
                workspaces,
                activeWorkspace,
                isLoading,
                login,
                register,
                logout,
                selectWorkspace,
                createNewWorkspace,
            }}
        >
            {children}
        </AuthContext.Provider>
    );
}

export function useAuth() {
    const context = useContext(AuthContext);
    if (!context) {
        throw new Error('useAuth deve ser usado dentro de um AuthProvider');
    }
    return context;
}
