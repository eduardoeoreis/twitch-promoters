import React from 'react';

export interface GameOption {
  value: string;
  label: string;
}

export const GAME_OPTIONS: GameOption[] = [
  { value: "Counter-Strike", label: "🔫 CS:GO / CS2" },
  { value: "Just Chatting", label: "💬 Just Chatting" },
  { value: "Slots & Casino", label: "🎰 Virtual Casino" },
  { value: "VALORANT", label: "🎯 Valorant" },
  { value: "Minecraft", label: "🧱 Minecraft" },
  { value: "Dota 2", label: "⚔️ DOTA 2" },
  { value: "IRL", label: "🚶 IRL" },
  { value: "Grand Theft Auto V", label: "🚗 GTA 5" },
  { value: "League of Legends", label: "🏆 League of Legends" },
  { value: "PUBG: BATTLEGROUNDS", label: "🪂 PUBG" },
  { value: "Fortnite", label: "🧗 Fortnite" },
  { value: "Apex Legends", label: "⚡ Apex Legends" },
  { value: "EA Sports FC 25", label: "⚽ EA FC 26" },
  { value: "Call of Duty: Warzone", label: "💥 Warzone" },
  { value: "Overwatch 2", label: "🛡️ Overwatch" },
  { value: "Tom Clancy's Rainbow Six Siege", label: "🧱 Rainbow Six" },
];

interface GameSelectorProps {
  selectedGame: string;
  onChange: (gameValue: string, gameLabel: string) => void;
  disabled?: boolean;
  allowedGames?: string[];
}

export const GameSelector: React.FC<GameSelectorProps> = ({
  selectedGame,
  onChange,
  disabled = false,
  allowedGames = [],
}) => {
  // Filtra as opções de jogos se houver restrições
  const hasRestrictions = allowedGames && allowedGames.length > 0 && !allowedGames.includes('*');
  const filteredOptions = hasRestrictions
    ? GAME_OPTIONS.filter((opt) =>
        allowedGames.some((g) => g.trim().toLowerCase() === opt.value.toLowerCase())
      )
    : GAME_OPTIONS;

  // Auto-seleciona a primeira opção disponível se a atual não for mais permitida
  React.useEffect(() => {
    if (hasRestrictions && filteredOptions.length > 0) {
      const isCurrentAllowed = filteredOptions.some((opt) => opt.value === selectedGame);
      if (!isCurrentAllowed) {
        onChange(filteredOptions[0].value, filteredOptions[0].label);
      }
    }
  }, [allowedGames, selectedGame]);

  return (
    <section className="game-selector glass-panel">
      <label className="section-label">
        Categoria / Jogo {hasRestrictions && <span style={{ color: '#c09fff', fontSize: '0.8rem', fontWeight: 'normal', marginLeft: '0.5rem' }}>(Restrito por Permissão)</span>}
      </label>
      <div className="game-grid">
        {filteredOptions.length === 0 ? (
          <div style={{ color: '#ef4444', fontSize: '0.88rem', padding: '0.5rem 0' }}>
            Nenhum jogo disponível ou autorizado na sua conta.
          </div>
        ) : (
          filteredOptions.map((game) => {
            const isActive = game.value === selectedGame;
            return (
              <button
                key={game.value}
                type="button"
                className={`game-chip ${isActive ? 'active' : ''}`}
                onClick={() => onChange(game.value, game.label)}
                disabled={disabled}
              >
                {game.label}
              </button>
            );
          })
        )}
      </div>
    </section>
  );
};

export default GameSelector;
