# pyrefly: ignore [missing-import]
import pytest
from app.services.chat_analyzer import calculate_final_score
from app.services.socialblade import calculate_history_score

def test_calculate_history_score_organic():
    """Valida um canal com crescimento saudável e sem anomalias (deve pontuar alto)."""
    # Histórico de 30 dias com média estável de ~15 seguidores por dia
    history = [{'gained': 15} for _ in range(30)]
    
    score, reason, color = calculate_history_score(history)
    assert score == 10
    assert "Crescimento/histórico aparentemente orgânico" in reason
    assert color == "green"

def test_calculate_history_score_explosive_growth():
    """Valida um canal com crescimento diário muito acima do limite (deve ser penalizado por follow-bot)."""
    # 29 dias ganhando 10 seguidores e 1 dia com pico anormal de 1000 seguidores
    history = [{'gained': 10} for _ in range(29)] + [{'gained': 1000}]
    
    score, reason, color = calculate_history_score(history)
    assert score < 5
    assert "Pico anormal de seguidores" in reason
    assert color == "red"

def test_calculate_history_score_ban_waves():
    """Valida um canal com quedas abruptas de seguidores (Ban Waves)."""
    # 29 dias ganhando 15 seguidores e 1 dia perdendo 600 seguidores (limpeza de bots)
    history = [{'gained': 15} for _ in range(29)] + [{'gained': -600}]
    
    score, reason, color = calculate_history_score(history)
    assert score <= 2
    assert "Queda massiva de seguidores" in reason
    assert color == "red"

def test_calculate_final_score_both_good():
    """Valida a média ponderada com boas notas de chat e histórico (inclui bônus de concordância)."""
    chat_res = {"score": 9.0, "reason": "Chat ativo"}
    hist_res = {"score": 8.0, "reason": "Histórico limpo"}
    
    final_res = calculate_final_score(chat_res, hist_res)
    # Ponderação: (8.0 * 0.55) + (9.0 * 0.45) = 4.4 + 4.05 = 8.45
    # Bônus: hist >= 8 e chat >= 7 -> +0.5 -> 8.45 + 0.5 = 8.95 -> round(..., 1) = 8.9
    assert final_res["score"] == 8.9
    assert "ambos orgânicos" in final_res["reason"]

def test_calculate_final_score_one_offline():
    """Valida o cálculo quando o streamer está offline (nota do chat é '-')."""
    chat_res = {"score": "-", "reason": "Streamer está offline"}
    hist_res = {"score": 7.0, "reason": "Histórico limpo"}
    
    final_res = calculate_final_score(chat_res, hist_res)
    assert final_res["score"] == 7.0  # Sem nota de chat, nota final ponderada assume 7.0 (hist 7.0 * 0.70 + 7.0 * 0.30)
    assert "nota baseada no histórico" in final_res["reason"]

def test_calculate_final_score_both_offline():
    """Valida o cenário extremo onde ambas as notas não estão disponíveis (deve dar nota neutra 5.0)."""
    chat_res = {"score": "-", "reason": "Offline"}
    hist_res = {"score": "-", "reason": "Sem dados"}
    
    final_res = calculate_final_score(chat_res, hist_res)
    assert final_res["score"] == 5.0
    assert "nota neutra" in final_res["reason"]
