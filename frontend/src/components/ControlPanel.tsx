import React from 'react';
import { Button } from './ui/Button';

interface ControlPanelProps {
  minViews: number;
  setMinViews: (val: number) => void;
  maxViews: number;
  setMaxViews: (val: number) => void;
  duration: number;
  setDuration: (val: number) => void;
  isSearching: boolean;
  isAuditing: boolean;
  isClearing: boolean;
  canAudit: boolean;
  onStartSearch: () => void;
  onStartAudit: () => void;
  onStopAudit: () => void;
  onClearSheet: () => void;
}

export const ControlPanel: React.FC<ControlPanelProps> = ({
  minViews,
  setMinViews,
  maxViews,
  setMaxViews,
  duration,
  setDuration,
  isSearching,
  isAuditing,
  isClearing,
  canAudit,
  onStartSearch,
  onStartAudit,
  onStopAudit,
  onClearSheet,
}) => {
  const disabledInputs = isSearching || isAuditing || isClearing;

  const handleStartSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (minViews > maxViews) {
      alert('Erro: O mínimo de views não pode ser maior que o máximo.');
      return;
    }
    onStartSearch();
  };

  return (
    <section className="controls glass-panel">
      <form onSubmit={handleStartSearch}>
        <div className="controls-row">
          <div className="controls-inputs">
            <div className="input-group">
              <label htmlFor="min-views">Mínimo de Views</label>
              <input
                type="number"
                id="min-views"
                value={minViews}
                onChange={(e) => setMinViews(Math.max(0, parseInt(e.target.value) || 0))}
                disabled={disabledInputs}
                min="0"
              />
            </div>
            
            <div className="input-separator">—</div>
            
            <div className="input-group">
              <label htmlFor="max-views">Máximo de Views</label>
              <input
                type="number"
                id="max-views"
                value={maxViews}
                onChange={(e) => setMaxViews(Math.max(1, parseInt(e.target.value) || 1))}
                disabled={disabledInputs}
                min="1"
              />
            </div>
          </div>

          <div className="time-selector-group">
            <div className="input-group">
              <label htmlFor="chat-duration">⏱ Tempo de Análise (min)</label>
              <input
                type="number"
                id="chat-duration"
                value={duration}
                onChange={(e) => setDuration(Math.max(1, parseInt(e.target.value) || 1))}
                disabled={disabledInputs}
                min="1"
                max="30"
              />
            </div>
          </div>
        </div>

        <div className="controls-buttons" style={{ marginTop: '1.25rem' }}>
          <Button
            type="submit"
            variant="primary"
            isLoading={isSearching}
            disabled={isAuditing || isClearing}
            icon="▶"
          >
            {isSearching ? 'Buscando...' : 'Start Bot'}
          </Button>

          <Button
            type="button"
            variant="audit"
            onClick={onStartAudit}
            isLoading={isAuditing && !isSearching}
            disabled={!canAudit || isSearching || isClearing}
            icon="🕵️"
          >
            Auditar Canais
          </Button>

          {isAuditing && (
            <Button
              type="button"
              variant="stop"
              onClick={onStopAudit}
              icon="⏹"
            >
              Parar Auditoria
            </Button>
          )}

          <Button
            type="button"
            variant="danger"
            onClick={onClearSheet}
            isLoading={isClearing}
            disabled={isSearching || isAuditing}
            icon="🗑"
            title="Apaga todos os dados da planilha do Google Sheets"
          >
            {isClearing ? 'Limpando...' : 'Limpar Planilha'}
          </Button>
        </div>
      </form>
    </section>
  );
};
export default ControlPanel;
