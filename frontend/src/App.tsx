import React, { useState, useEffect, useRef } from 'react';
import { GameSelector } from './components/GameSelector';
import { ControlPanel } from './components/ControlPanel';
import { StreamersTable, type Streamer } from './components/StreamersTable';
import api from './services/api';
import { Search, AlertCircle, LogOut, Shield } from 'lucide-react';
import { AuthProvider, useAuth } from './components/AuthContext';
import { AuthViews } from './components/AuthViews';
import { PendingView } from './components/PendingView';
import { AdminView } from './components/AdminView';

interface ToastState {
  message: string;
  type: 'success' | 'error' | 'info';
}

const AppContent: React.FC = () => {
  const { user, token, loading, logout } = useAuth();
  const [showAdmin, setShowAdmin] = useState(false);

  // Configurações do Filtro
  const [selectedGame, setSelectedGame] = useState<string>('Counter-Strike');
  const [selectedGameLabel, setSelectedGameLabel] = useState<string>('🔫 CS:GO / CS2');
  const [minViews, setMinViews] = useState<number>(80);
  const [maxViews, setMaxViews] = useState<number>(100);
  const [duration, setDuration] = useState<number>(2); // em minutos

  // Estados dos Streamers
  const [streamers, setStreamers] = useState<Streamer[]>([]);
  
  // Status de Processos
  const [isSearching, setIsSearching] = useState<boolean>(false);
  const [isAuditing, setIsAuditing] = useState<boolean>(false);
  const [isClearing, setIsClearing] = useState<boolean>(false);
  const [uiState, setUiState] = useState<'empty' | 'loading' | 'no-results' | 'results'>('empty');

  // Estado da Auditoria ativa por linha
  const [activeRowIndex, setActiveRowIndex] = useState<number | null>(null);
  const [activeStep, setActiveStep] = useState<'chat' | 'history' | 'final' | null>(null);
  
  // Toast flutuante
  const [toast, setToast] = useState<ToastState | null>(null);
  const toastTimeoutRef = useRef<number | null>(null);
  
  // Referência para controlar interrupção da auditoria
  const stopAnalysisRequested = useRef<boolean>(false);

  // Mostrar Toast temporário
  const showToast = (message: string, type: 'success' | 'error' | 'info' = 'success') => {
    if (toastTimeoutRef.current) {
      window.clearTimeout(toastTimeoutRef.current);
    }
    setToast({ message, type });
    toastTimeoutRef.current = window.setTimeout(() => {
      setToast(null);
    }, 4000);
  };

  // Carregar os streamers salvos na planilha
  const loadSavedStreamers = async (showLoadingState = true) => {
    if (!token || !user || !user.isActive) return;
    
    if (showLoadingState) {
      setUiState('loading');
    }
    try {
      const response = await api.get('/get_streamers');
      if (response.data.success) {
        const data = response.data.data;
        setStreamers(data);
        if (data.length === 0) {
          setUiState('empty');
        } else {
          setUiState('results');
        }
      } else {
        setUiState('empty');
      }
    } catch (error) {
      console.error('Erro ao carregar planilha:', error);
      showToast('❌ Falha ao carregar streamers da planilha.', 'error');
      setUiState('empty');
    }
  };

  // Carregar dados na inicialização apenas se logado e ativo
  useEffect(() => {
    if (token && user && user.isActive) {
      loadSavedStreamers();
    }
    return () => {
      if (toastTimeoutRef.current) {
        window.clearTimeout(toastTimeoutRef.current);
      }
    };
  }, [token, user]);

  // Executa o Bot buscador de streams
  const handleStartSearch = async () => {
    // Validação preventiva de categorias
    const allowed = user?.allowedGames || [];
    if (allowed.length > 0 && !allowed.includes('*')) {
      const isAllowed = allowed.some(g => g.trim().toLowerCase() === selectedGame.toLowerCase());
      if (!isAllowed) {
        showToast('❌ Você não tem permissão para realizar buscas nesta categoria.', 'error');
        return;
      }
    }

    setIsSearching(true);
    setUiState('loading');
    try {
      const response = await api.post('/run_bot', {
        min_views: minViews,
        max_views: maxViews,
        game_name: selectedGame
      });

      if (response.data.success) {
        await loadSavedStreamers(false);
        const count = response.data.data.length;
        showToast(`✅ Busca finalizada! ${count} novos streamers adicionados.`, 'success');
      } else {
        throw new Error(response.data.message || 'Erro desconhecido');
      }
    } catch (error: any) {
      console.error(error);
      const msg = error.response?.data?.detail || error.message || 'Falha ao rodar bot.';
      showToast(`❌ Erro no Bot: ${msg}`, 'error');
      await loadSavedStreamers(false);
    } finally {
      setIsSearching(false);
    }
  };

  // Limpa a planilha do Google Sheets
  const handleClearSheet = async () => {
    const confirmed = window.confirm('⚠️ Tem certeza? Isso irá apagar TODOS os dados da planilha do Google Sheets. Esta ação é irreversível.');
    if (!confirmed) return;

    setIsClearing(true);
    try {
      const response = await api.post('/clear_sheet');
      if (response.data.success) {
        setStreamers([]);
        setUiState('empty');
        showToast('🗑 Planilha zerada com sucesso!', 'success');
      }
    } catch (error: any) {
      console.error(error);
      showToast('❌ Falha ao limpar planilha.', 'error');
    } finally {
      setIsClearing(false);
    }
  };

  // Executa Auditoria Sequencial
  const handleStartAudit = async () => {
    if (streamers.length === 0) return;
    
    setIsAuditing(true);
    stopAnalysisRequested.current = false;
    
    const selectedDuration = duration * 60;
    const durationLabel = duration >= 1 ? `${duration} min` : `${selectedDuration}s`;
    
    showToast(`🕵️ Iniciando auditoria sequencial de chat (${durationLabel}) e histórico...`, 'info');
    
    const updatedStreamers = [...streamers];
    
    for (let i = 0; i < updatedStreamers.length; i++) {
      if (stopAnalysisRequested.current) {
        break;
      }
      
      setActiveRowIndex(i);
      setActiveStep('chat');
      
      const streamer = updatedStreamers[i];
      
      try {
        const response = await api.post('/audit_channel', {
          streamer_name: streamer.nome,
          viewer_count: streamer.views,
          duration: selectedDuration
        });
        
        if (response.data.success) {
          const { chat, history, final } = response.data;
          
          updatedStreamers[i] = {
            ...streamer,
            nota_chat: chat.score,
            motivo_chat: chat.reason,
            nota_hist: history.score,
            motivo_hist: history.reason,
            nota_final: final.score,
            motivo_final: final.reason
          };
          
          setStreamers([...updatedStreamers]);
        } else {
          updatedStreamers[i] = {
            ...streamer,
            nota_chat: 'Erro',
            nota_hist: 'Erro',
            nota_final: 'Erro',
            motivo_final: 'Erro ao processar auditoria no backend.'
          };
          setStreamers([...updatedStreamers]);
        }
      } catch (err: any) {
        console.error('Erro na auditoria de', streamer.nome, err);
        updatedStreamers[i] = {
          ...streamer,
          nota_chat: 'Erro',
          nota_hist: 'Erro',
          nota_final: 'Erro',
          motivo_final: err.response?.data?.detail || 'Erro na conexão de rede.'
        };
        setStreamers([...updatedStreamers]);
      }
    }
    
    setActiveRowIndex(null);
    setActiveStep(null);
    setIsAuditing(false);
    
    if (stopAnalysisRequested.current) {
      showToast('⏹ Auditoria interrompida pelo usuário.', 'error');
    } else {
      showToast('✅ Auditoria de canais concluída com sucesso!', 'success');
    }
  };

  const handleStopAudit = () => {
    stopAnalysisRequested.current = true;
    showToast('⏳ Solicitando parada imediata...', 'info');
  };

  const selectedDurationLabel = duration >= 1 ? `${duration} min` : `${duration * 60}s`;

  // --- CONTROLE DE ROTAS E RENDERIZAÇÃO ---

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#0b0c10]">
        <div className="bouncing-loader">
          <div></div><div></div><div></div>
        </div>
      </div>
    );
  }

  if (!token || !user) {
    return <AuthViews />;
  }

  if (!user.isActive) {
    return <PendingView />;
  }

  if (showAdmin && user.isAdmin) {
    return <AdminView adminEmail={user.email} onBack={() => setShowAdmin(false)} />;
  }

  return (
    <div className="app-container animate-fade-in">
      {/* Header */}
      <header className="glass-panel">
        <div className="header-top-row">
          <div className="logo">
            <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round"><path d="M21 2H3v16h5v4l4-4h5l4-4V2zM11 11V7M16 11V7"/></svg>
            <h1>Twitch Promoter Bot</h1>
          </div>
          
          <div className="header-actions">
            {user.isAdmin && (
              <button 
                onClick={() => setShowAdmin(true)}
                className="admin-btn active:scale-95"
              >
                <Shield size={14} />
                <span>Painel Admin</span>
              </button>
            )}
            <button 
              onClick={logout}
              className="logout-btn active:scale-95"
            >
              <LogOut size={14} />
              <span>Sair</span>
            </button>
          </div>
        </div>
        <p className="subtitle">
          Filtre streamers de categorias gamers, capture contatos e audite a organicidade de visualizações cruzando chat IRC e histórico no SocialBlade.
        </p>
      </header>

      {/* Seletor de Categoria */}
      <GameSelector
        selectedGame={selectedGame}
        onChange={(val, label) => {
          setSelectedGame(val);
          setSelectedGameLabel(label);
        }}
        disabled={isSearching || isAuditing || isClearing}
        allowedGames={user.allowedGames}
      />

      {/* Painel de Filtros e Ações */}
      <ControlPanel
        minViews={minViews}
        setMinViews={setMinViews}
        maxViews={maxViews}
        setMaxViews={setMaxViews}
        duration={duration}
        setDuration={setDuration}
        isSearching={isSearching}
        isAuditing={isAuditing}
        isClearing={isClearing}
        canAudit={streamers.length > 0}
        onStartSearch={handleStartSearch}
        onStartAudit={handleStartAudit}
        onStopAudit={handleStopAudit}
        onClearSheet={handleClearSheet}
      />

      {/* Dashboard de Resultados */}
      <section className="dashboard">
        <div className="dashboard-header">
          <div className="dashboard-header-left">
            <h2>Resultados da Busca</h2>
            <span className="game-tag">{selectedGameLabel}</span>
          </div>
          <span className="badge">
            {streamers.length} {streamers.length === 1 ? 'streamer salvo' : 'streamers salvos'}
          </span>
        </div>

        <div className="results-container glass-panel">
          {uiState === 'loading' && (
            <div className="state-message">
              <div className="bouncing-loader">
                <div></div><div></div><div></div>
              </div>
              <p>O bot está varrendo a Twitch... Aguarde.</p>
            </div>
          )}

          {uiState === 'empty' && (
            <div className="state-message">
              <Search size={44} opacity={0.4} />
              <p>Selecione um jogo/categoria acima e clique em "Start Bot" para iniciar a busca.</p>
            </div>
          )}

          {uiState === 'no-results' && (
            <div className="state-message">
              <AlertCircle size={44} opacity={0.4} />
              <p>Nenhuma transmissão atendeu aos critérios de visualizações neste momento.</p>
            </div>
          )}

          {uiState === 'results' && (
            <StreamersTable
              streamers={streamers}
              activeRowIndex={activeRowIndex}
              activeStep={activeStep}
              isAuditing={isAuditing}
              selectedDurationLabel={selectedDurationLabel}
            />
          )}
        </div>
        
        <div className="footer-note">
          <p>
            💡 Todos os dados são sincronizados no{' '}
            <a 
              href={`https://docs.google.com/spreadsheets/d/${import.meta.env.VITE_SPREADSHEET_ID || ''}`} 
              target="_blank" 
              rel="noopener noreferrer"
            >
              Google Sheets
            </a>.
          </p>
        </div>
      </section>

      {/* Toast flutuante */}
      {toast && (
        <div className={`toast toast-${toast.type} toast-visible`}>
          {toast.message}
        </div>
      )}
    </div>
  );
};

export const App: React.FC = () => {
  return (
    <AuthProvider>
      <AppContent />
    </AuthProvider>
  );
};

export default App;
