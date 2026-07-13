import React from 'react';
import { Badge } from './ui/Badge';

export interface Streamer {
  nome: string;
  views: number | string;
  contato: string;
  url: string;
  nota_chat?: string | number;
  motivo_chat?: string;
  nota_hist?: string | number;
  motivo_hist?: string;
  nota_final?: string | number;
  motivo_final?: string;
}

interface StreamersTableProps {
  streamers: Streamer[];
  activeRowIndex: number | null; // Index da linha sendo auditada atualmente
  activeStep: 'chat' | 'history' | 'final' | null; // Etapa atual da auditoria da linha ativa
  isAuditing: boolean;
  selectedDurationLabel: string;
}

export const StreamersTable: React.FC<StreamersTableProps> = ({
  streamers,
  activeRowIndex,
  activeStep,
  isAuditing,
  selectedDurationLabel,
}) => {
  
  // Função auxiliar para determinar o conteúdo da coluna de Chat de forma dinâmica
  const renderChatCol = (streamer: Streamer, index: number) => {
    const isCurrent = isAuditing && index === activeRowIndex;
    const isFuture = isAuditing && activeRowIndex !== null && index > activeRowIndex;
    const isPast = activeRowIndex !== null && index < activeRowIndex;

    if (isCurrent) {
      if (activeStep === 'chat') {
        return (
          <Badge color="blue" className="pulse">
            ⏳ Chat ({selectedDurationLabel})...
          </Badge>
        );
      }
      // Se já passou da etapa de chat na linha atual, mostra o que veio da nota se existir
    }

    if (isFuture) {
      return <Badge color="neutral">Aguardando...</Badge>;
    }

    if (streamer.nota_chat) {
      const scoreStr = String(streamer.nota_chat);
      if (scoreStr === '-') {
        return <Badge color="yellow" title={streamer.motivo_chat}>Offline</Badge>;
      }
      const score = parseFloat(scoreStr);
      const color = score <= 3 ? 'red' : score <= 6 ? 'yellow' : 'green';
      return (
        <Badge color={color} title={streamer.motivo_chat} className="cursor-help">
          Nota: {score}/10
        </Badge>
      );
    }

    if (isPast) {
      return <Badge color="red">Cancelado</Badge>;
    }

    return <Badge color="neutral">Aguardando...</Badge>;
  };

  // Função auxiliar para determinar o conteúdo da coluna de Histórico
  const renderHistCol = (streamer: Streamer, index: number) => {
    const isCurrent = isAuditing && index === activeRowIndex;
    const isFuture = isAuditing && activeRowIndex !== null && index > activeRowIndex;
    const isPast = activeRowIndex !== null && index < activeRowIndex;

    if (isCurrent) {
      if (activeStep === 'chat') {
        return <Badge color="neutral">Aguardando...</Badge>;
      }
      if (activeStep === 'history' || activeStep === 'final') {
        return (
          <Badge color="blue" className="pulse">
            ⏳ Histórico...
          </Badge>
        );
      }
    }

    if (isFuture) {
      return <Badge color="neutral">Aguardando...</Badge>;
    }

    if (streamer.nota_hist) {
      const scoreStr = String(streamer.nota_hist);
      if (scoreStr === '-') {
        return <Badge color="yellow" title={streamer.motivo_hist}>Sem dados</Badge>;
      }
      const score = parseFloat(scoreStr);
      const color = score <= 3 ? 'red' : score <= 6 ? 'yellow' : 'green';
      return (
        <Badge color={color} title={streamer.motivo_hist} className="cursor-help">
          Nota: {score}/10
        </Badge>
      );
    }

    if (isPast) {
      return <Badge color="red">Cancelado</Badge>;
    }

    return <Badge color="neutral">Aguardando...</Badge>;
  };

  // Função auxiliar para determinar o conteúdo da coluna de Nota Final
  const renderFinalCol = (streamer: Streamer, index: number) => {
    const isCurrent = isAuditing && index === activeRowIndex;
    const isFuture = isAuditing && activeRowIndex !== null && index > activeRowIndex;
    const isPast = activeRowIndex !== null && index < activeRowIndex;

    if (isCurrent) {
      if (activeStep === 'final') {
        return (
          <Badge color="purple" className="pulse">
            ⏳ Calculando...
          </Badge>
        );
      }
      return <Badge color="neutral">Aguardando...</Badge>;
    }

    if (isFuture) {
      return <Badge color="neutral">Aguardando...</Badge>;
    }

    if (streamer.nota_final) {
      const score = parseFloat(String(streamer.nota_final));
      let finalClass = 'final-score-green';
      let finalIcon = '🟢';
      if (score <= 3) {
        finalClass = 'final-score-red';
        finalIcon = '🔴';
      } else if (score <= 6) {
        finalClass = 'final-score-yellow';
        finalIcon = '🟡';
      }
      return (
        <span 
          className={`final-score-badge ${finalClass}`} 
          title={streamer.motivo_final}
        >
          {finalIcon} {score}/10
        </span>
      );
    }

    if (isPast) {
      return <Badge color="red">Cancelado</Badge>;
    }

    return <Badge color="neutral">Aguardando...</Badge>;
  };

  return (
    <div className="table-wrapper">
      <table>
        <thead>
          <tr>
            <th>Streamer</th>
            <th>Views</th>
            <th>Contato</th>
            <th>Chat</th>
            <th>Histórico</th>
            <th>⭐ Nota Final</th>
            <th>Ação</th>
          </tr>
        </thead>
        <tbody>
          {streamers.map((streamer, index) => (
            <tr key={`${streamer.nome}-${index}`}>
              <td className="streamer-name">{streamer.nome}</td>
              <td>
                <Badge color="neutral">{streamer.views}</Badge>
              </td>
              <td className="contact-info">{streamer.contato}</td>
              <td>{renderChatCol(streamer, index)}</td>
              <td>{renderHistCol(streamer, index)}</td>
              <td>{renderFinalCol(streamer, index)}</td>
              <td>
                <a
                  href={streamer.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="action-link"
                >
                  Ver Canal →
                </a>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};
export default StreamersTable;
