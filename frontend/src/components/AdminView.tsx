import React, { useState, useEffect } from 'react';
import api from '../services/api';
import { ArrowLeft, UserCheck, UserX, Shield, ShieldAlert, Loader2, RefreshCw, Gamepad2, Plus, X } from 'lucide-react';
import { GAME_OPTIONS } from './GameSelector';

interface UserItem {
  email: string;
  is_active: boolean;
  is_admin: boolean;
  created_at: string;
  allowed_games: string[];
}

interface AdminViewProps {
  onBack: () => void;
  adminEmail: string;
}

export const AdminView: React.FC<AdminViewProps> = ({ onBack, adminEmail }) => {
  const [users, setUsers] = useState<UserItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Estados do Modal de Categorias
  const [showGamesModal, setShowGamesModal] = useState(false);
  const [selectedUser, setSelectedUser] = useState<UserItem | null>(null);
  const [selectedGameToAdd, setSelectedGameToAdd] = useState('');
  const [tempGamesList, setTempGamesList] = useState<string[]>([]);
  const [savingGames, setSavingGames] = useState(false);

  const fetchUsers = async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await api.get('/auth/admin/users');
      setUsers(response.data);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Erro ao carregar lista de usuários.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchUsers();
  }, []);

  const handleUpdateUser = async (email: string, currentApproved: boolean, currentAdmin: boolean, type: 'approve' | 'admin') => {
    setActionLoading(email + '-' + type);
    setError(null);
    
    // Determina os novos valores com base no toggle clicado
    const nextApproved = type === 'approve' ? !currentApproved : currentApproved;
    const nextAdmin = type === 'admin' ? !currentAdmin : currentAdmin;

    try {
      await api.post(`/auth/admin/users/${encodeURIComponent(email)}/approve`, {
        approved: nextApproved,
        admin: nextAdmin
      });
      
      // Atualiza o estado local para evitar re-fetch de rede inteiro
      setUsers(prev => prev.map(u => {
        if (u.email === email) {
          return { ...u, is_active: nextApproved, is_admin: nextAdmin };
        }
        return u;
      }));
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Falha ao atualizar o usuário.');
    } finally {
      setActionLoading(null);
    }
  };

  const handleOpenGamesModal = (user: UserItem) => {
    setSelectedUser(user);
    setTempGamesList(user.allowed_games || []);
    setSelectedGameToAdd('');
    setShowGamesModal(true);
  };

  const handleAddGame = (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    const game = selectedGameToAdd.trim();
    if (game && !tempGamesList.includes(game)) {
      setTempGamesList([...tempGamesList, game]);
      setSelectedGameToAdd('');
    }
  };

  const handleRemoveGame = (game: string) => {
    setTempGamesList(tempGamesList.filter(g => g !== game));
  };

  const handleSaveGames = async () => {
    if (!selectedUser) return;
    setSavingGames(true);
    setError(null);
    try {
      await api.post(`/auth/admin/users/${encodeURIComponent(selectedUser.email)}/approve`, {
        approved: selectedUser.is_active,
        admin: selectedUser.is_admin,
        allowed_games: tempGamesList
      });
      
      // Atualiza localmente o usuário
      setUsers(prev => prev.map(u => {
        if (u.email === selectedUser.email) {
          return { ...u, allowed_games: tempGamesList };
        }
        return u;
      }));
      setShowGamesModal(false);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Falha ao atualizar categorias permitidas.');
    } finally {
      setSavingGames(false);
    }
  };

  const getGameLabel = (value: string) => {
    const found = GAME_OPTIONS.find(g => g.value === value);
    return found ? found.label : value;
  };

  const formatDate = (isoString: string) => {
    try {
      const date = new Date(isoString);
      return date.toLocaleDateString('pt-BR') + ' ' + date.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' });
    } catch {
      return isoString;
    }
  };

  return (
    <div className="admin-container">
      <div className="admin-content-wrapper auth-fade-in">
        {/* Cabeçalho */}
        <div className="admin-header">
          <div className="admin-header-title-row">
            <button onClick={onBack} className="admin-back-btn">
              <ArrowLeft className="w-5 h-5" />
            </button>
            <div className="admin-title-group">
              <h1>Administração de Usuários</h1>
              <p>Libere acessos e gerencie privilégios na planilha Google Sheets</p>
            </div>
          </div>

          <button onClick={fetchUsers} disabled={loading} className="admin-refresh-btn">
            <RefreshCw className={loading ? 'animate-spin' : ''} style={{ width: '16px', height: '16px' }} />
            <span>Atualizar</span>
          </button>
        </div>

        {error && (
          <div className="auth-alert auth-alert-error" style={{ marginBottom: '1.5rem' }}>
            <span>{error}</span>
          </div>
        )}

        <div className="admin-table-card">
          {loading ? (
            <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', padding: '5rem 0', gap: '1rem', color: '#9ca3af' }}>
              <Loader2 className="animate-spin text-[#9146FF]" style={{ width: '32px', height: '32px', display: 'block', margin: '0 auto' }} />
              <p style={{ fontSize: '0.88rem', margin: 0 }}>Carregando usuários do Google Sheets...</p>
            </div>
          ) : users.length === 0 ? (
            <div style={{ textAlign: 'center', padding: '5rem 0', color: '#9ca3af' }}>
              Nenhum usuário cadastrado além do administrador.
            </div>
          ) : (
            <div className="admin-table-responsive">
              <table className="admin-table">
                <thead>
                  <tr>
                    <th>Usuário</th>
                    <th>Data de Cadastro</th>
                    <th style={{ textAlign: 'center' }}>Status</th>
                    <th style={{ textAlign: 'center' }}>Privilégio</th>
                    <th style={{ textAlign: 'right' }}>Ações</th>
                  </tr>
                </thead>
                <tbody>
                  {users.map((item) => {
                    const isSelf = item.email.toLowerCase() === adminEmail.toLowerCase();
                    const approvingLoading = actionLoading === item.email + '-approve';
                    const adminLoading = actionLoading === item.email + '-admin';

                    return (
                      <tr key={item.email}>
                        <td>
                          <div className="admin-user-cell">
                            <span className="admin-user-email">{item.email}</span>
                            {isSelf && <span className="admin-user-self-badge">Você</span>}
                          </div>
                        </td>
                        <td style={{ color: '#9ca3af' }}>
                          {formatDate(item.created_at)}
                        </td>
                        <td style={{ textAlign: 'center' }}>
                          <span className={`admin-status-badge ${item.is_active ? 'admin-status-active' : 'admin-status-pending'}`}>
                            {item.is_active ? 'Aprovado' : 'Pendente'}
                          </span>
                        </td>
                        <td style={{ textAlign: 'center' }}>
                          <span className={`admin-role-badge ${item.is_admin ? 'admin-role-admin' : 'admin-role-member'}`}>
                            {item.is_admin ? 'Admin' : 'Membro'}
                          </span>
                        </td>
                        <td>
                          <div className="admin-actions-cell">
                            {/* Botão de aprovação */}
                            <button
                              onClick={() => handleUpdateUser(item.email, item.is_active, item.is_admin, 'approve')}
                              disabled={isSelf || approvingLoading || adminLoading}
                              className={`admin-action-btn ${item.is_active ? 'admin-btn-suspend' : 'admin-btn-approve'}`}
                              title={item.is_active ? 'Suspender Usuário' : 'Aprovar Usuário'}
                            >
                              {approvingLoading ? (
                                <Loader2 className="animate-spin" style={{ width: '16px', height: '16px' }} />
                              ) : item.is_active ? (
                                <UserX style={{ width: '16px', height: '16px' }} />
                              ) : (
                                <UserCheck style={{ width: '16px', height: '16px' }} />
                              )}
                            </button>

                            {/* Botão de Admin */}
                            <button
                              onClick={() => handleUpdateUser(item.email, item.is_active, item.is_admin, 'admin')}
                              disabled={isSelf || approvingLoading || adminLoading}
                              className={`admin-action-btn ${item.is_admin ? 'admin-btn-remove-admin' : 'admin-btn-make-admin'}`}
                              title={item.is_admin ? 'Remover Admin' : 'Tornar Admin'}
                            >
                              {adminLoading ? (
                                <Loader2 className="animate-spin" style={{ width: '16px', height: '16px' }} />
                              ) : item.is_admin ? (
                                <ShieldAlert style={{ width: '16px', height: '16px' }} />
                              ) : (
                                <Shield style={{ width: '16px', height: '16px' }} />
                              )}
                            </button>

                            {/* Botão de Categorias */}
                            <button
                              onClick={() => handleOpenGamesModal(item)}
                              disabled={isSelf || approvingLoading || adminLoading}
                              className="admin-action-btn"
                              title="Categorias Autorizadas"
                              style={{
                                color: '#c09fff',
                                borderColor: 'rgba(145, 70, 255, 0.15)',
                                background: 'rgba(145, 70, 255, 0.04)'
                              }}
                            >
                              <Gamepad2 style={{ width: '16px', height: '16px' }} />
                            </button>
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>

      {/* Modal de Categorias */}
      {showGamesModal && selectedUser && (
        <div className="admin-modal-overlay">
          <div className="admin-modal">
            <div className="admin-modal-header">
              <h2 className="admin-modal-title">Categorias Permitidas</h2>
              <button onClick={() => setShowGamesModal(false)} className="admin-modal-close-btn">
                <X style={{ width: '20px', height: '20px' }} />
              </button>
            </div>

            <div style={{ marginBottom: '1.25rem' }}>
              <p style={{ color: '#9ca3af', fontSize: '0.85rem', margin: '0 0 0.5rem 0' }}>
                Configurando acessos para: <strong>{selectedUser.email}</strong>
              </p>
              <p style={{ color: '#6b7280', fontSize: '0.78rem', margin: 0 }}>
                Se a lista estiver vazia, o usuário terá acesso total (busca livre em qualquer jogo).
              </p>
            </div>

            <form onSubmit={handleAddGame} style={{ display: 'flex', gap: '0.5rem', marginBottom: '1rem' }}>
              <select
                value={selectedGameToAdd}
                onChange={(e) => setSelectedGameToAdd(e.target.value)}
                className="auth-input"
                style={{
                  marginBottom: 0,
                  flex: 1,
                  background: '#1f2023',
                  color: 'white',
                  border: '1px solid rgba(255, 255, 255, 0.08)',
                  borderRadius: '10px',
                  height: '42px',
                  padding: '0 0.75rem',
                  cursor: 'pointer'
                }}
              >
                <option value="">Selecione um jogo...</option>
                {GAME_OPTIONS.map((g) => (
                  <option key={g.value} value={g.value}>
                    {g.label}
                  </option>
                ))}
              </select>
              <button
                type="submit"
                className="auth-btn"
                style={{ width: 'auto', padding: '0 1rem', display: 'flex', alignItems: 'center', justifyContent: 'center' }}
                disabled={!selectedGameToAdd}
              >
                <Plus style={{ width: '18px', height: '18px' }} />
              </button>
            </form>

            <div className="admin-tags-container">
              {tempGamesList.length === 0 ? (
                <span style={{ color: '#4b5563', fontSize: '0.8rem', fontStyle: 'italic', display: 'flex', alignItems: 'center' }}>
                  Nenhuma restrição (Acesso Irrestrito)
                </span>
              ) : (
                tempGamesList.map(game => (
                  <span key={game} className="admin-chip">
                    <span>{getGameLabel(game)}</span>
                    <button type="button" onClick={() => handleRemoveGame(game)} className="admin-chip-remove">
                      <X style={{ width: '12px', height: '12px' }} />
                    </button>
                  </span>
                ))
              )}
            </div>

            <div className="admin-modal-actions">
              <button
                onClick={() => setShowGamesModal(false)}
                className="auth-btn"
                style={{ background: 'rgba(255,255,255,0.05)', color: '#d1d5db', border: '1px solid rgba(255,255,255,0.1)', width: 'auto', padding: '0 1.25rem' }}
                disabled={savingGames}
              >
                Cancelar
              </button>
              <button
                onClick={handleSaveGames}
                className="auth-btn"
                style={{ width: 'auto', padding: '0 1.25rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}
                disabled={savingGames}
              >
                {savingGames && <Loader2 className="animate-spin" style={{ width: '16px', height: '16px' }} />}
                Salvar
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
