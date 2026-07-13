import React, { createContext, useContext, useState, useEffect } from 'react';
import type { ReactNode } from 'react';
import api from '../services/api';

export interface User {
  email: string;
  isActive: boolean;
  isAdmin: boolean;
  createdAt: string;
  allowedGames: string[];
}

interface AuthContextType {
  user: User | null;
  token: string | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string) => Promise<void>;
  logout: () => void;
  checkAuth: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(localStorage.getItem('twitch_promoter_token'));
  const [loading, setLoading] = useState<boolean>(true);

  const checkAuth = async () => {
    const currentToken = localStorage.getItem('twitch_promoter_token');
    if (!currentToken) {
      setUser(null);
      setToken(null);
      setLoading(false);
      return;
    }

    try {
      const response = await api.get('/auth/me');
      // Transforma chaves snake_case da API FastAPI para camelCase no React
      const userData: User = {
        email: response.data.email,
        isActive: response.data.is_active,
        isAdmin: response.data.is_admin,
        createdAt: response.data.created_at,
        allowedGames: response.data.allowed_games || [],
      };
      setUser(userData);
      setToken(currentToken);
    } catch (error: any) {
      console.error('Erro na autenticação inicial:', error);
      // Se a sessão expirou ou deu erro
      logout();
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    checkAuth();
  }, []);

  const login = async (email: string, password: string) => {
    setLoading(true);
    try {
      const response = await api.post('/auth/login', { email, password });
      const { access_token } = response.data;
      localStorage.setItem('twitch_promoter_token', access_token);
      setToken(access_token);
      
      // Carrega informações do usuário logado
      const userResponse = await api.get('/auth/me', {
        headers: { Authorization: `Bearer ${access_token}` }
      });
      
      const userData: User = {
        email: userResponse.data.email,
        isActive: userResponse.data.is_active,
        isAdmin: userResponse.data.is_admin,
        createdAt: userResponse.data.created_at,
        allowedGames: userResponse.data.allowed_games || [],
      };
      setUser(userData);
    } catch (error: any) {
      logout();
      const detail = error.response?.data?.detail || 'Erro ao realizar login.';
      throw new Error(detail);
    } finally {
      setLoading(false);
    }
  };

  const register = async (email: string, password: string) => {
    setLoading(true);
    try {
      await api.post('/auth/register', { email, password });
    } catch (error: any) {
      const detail = error.response?.data?.detail || 'Erro ao realizar cadastro.';
      throw new Error(detail);
    } finally {
      setLoading(false);
    }
  };

  const logout = () => {
    localStorage.removeItem('twitch_promoter_token');
    setUser(null);
    setToken(null);
    setLoading(false);
  };

  return (
    <AuthContext.Provider value={{ user, token, loading, login, register, logout, checkAuth }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth deve ser usado dentro de um AuthProvider');
  }
  return context;
};
