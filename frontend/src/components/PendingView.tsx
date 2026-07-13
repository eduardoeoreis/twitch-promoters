import React, { useState } from 'react';
import { useAuth } from './AuthContext';
import { Clock, LogOut, RefreshCw, AlertTriangle } from 'lucide-react';

export const PendingView: React.FC = () => {
  const { logout, checkAuth, user } = useAuth();
  const [checking, setChecking] = useState(false);

  const handleRefresh = async () => {
    setChecking(true);
    try {
      await checkAuth();
    } catch (e) {
      console.error(e);
    } finally {
      // Pequeno delay visual para o feedback do spinner
      setTimeout(() => setChecking(false), 600);
    }
  };

  return (
    <div className="auth-container">
      <div className="auth-card auth-fade-in" style={{ textAlign: 'center' }}>
        <div className="auth-logo-wrapper">
          <div className="auth-logo-bg" style={{ color: '#fbbf24', background: 'rgba(245, 158, 11, 0.1)', borderColor: 'rgba(245, 158, 11, 0.2)' }}>
            <Clock style={{ width: '38px', height: '38px' }} />
          </div>
        </div>

        <h2 className="auth-title">Aguardando Aprovação</h2>
        
        <div className="auth-alert" style={{ background: 'rgba(245, 158, 11, 0.08)', borderColor: 'rgba(245, 158, 11, 0.25)', color: '#fbbf24', textAlign: 'left', marginTop: '1rem', marginBottom: '1.5rem' }}>
          <AlertTriangle style={{ width: '18px', height: '18px', flexShrink: 0, marginTop: '0.1rem' }} />
          <div style={{ fontSize: '0.82rem', display: 'flex', flexDirection: 'column', gap: '0.25rem' }}>
            <p>
              Sua conta sob o e-mail <strong style={{ color: 'white' }}>{user?.email}</strong> foi cadastrada com sucesso.
            </p>
            <p>
              Para acessar as auditorias e as tabelas de streamers, um administrador precisa aprovar seu cadastro.
            </p>
          </div>
        </div>

        <p className="auth-subtitle" style={{ marginBottom: '2rem' }}>
          Se você já solicitou a liberação, clique abaixo para atualizar o status da sua conta.
        </p>

        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
          <button
            onClick={handleRefresh}
            disabled={checking}
            className="auth-btn"
            style={{ background: 'rgba(255, 255, 255, 0.05)', color: 'white', border: '1px solid rgba(255, 255, 255, 0.1)', boxShadow: 'none' }}
          >
            <RefreshCw className={checking ? 'animate-spin' : ''} style={{ width: '18px', height: '18px' }} />
            <span>Verificar Novamente</span>
          </button>

          <button
            onClick={logout}
            className="auth-btn"
            style={{ background: 'rgba(239, 68, 68, 0.1)', color: '#f87171', border: '1px solid rgba(239, 68, 68, 0.2)', boxShadow: 'none' }}
          >
            <LogOut style={{ width: '18px', height: '18px' }} />
            <span>Sair da Conta</span>
          </button>
        </div>
      </div>
    </div>
  );
};
