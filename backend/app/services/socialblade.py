import asyncio
import re
import requests
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any, Tuple
# pyrefly: ignore [missing-import]
from curl_cffi import requests as cffi_requests
from app.core.config import settings
from app.services.twitch import get_twitch_access_token

def _sync_get_follower_history(streamer_name: str) -> Optional[List[Dict[str, Any]]]:
    """Função síncrona para buscar o histórico de seguidores no SocialBlade usando curl_cffi."""
    try:
        url = f"https://socialblade.com/twitch/user/{streamer_name}"
        # Impersonate Chrome para passar pelas proteções antibot básicas do Cloudflare
        r = cffi_requests.get(url, impersonate="chrome110", timeout=15)
        if r.status_code != 200:
            return None
            
        # Regex para encontrar os dados estruturados de seguidores inseridos na página
        matches = re.findall(r'"date":"([^"]+)","followers":(\d+)', r.text)
        if not matches:
            return None
            
        history = []
        for i in range(1, len(matches)):
            date = matches[i][0]
            diff = int(matches[i][1]) - int(matches[i-1][1])
            history.append({
                'date': date, 
                'gained': diff, 
                'total': int(matches[i][1])
            })
            
        return history
    except Exception as e:
        print(f"Erro ao buscar histórico do SocialBlade para {streamer_name}: {e}")
        return None

async def get_follower_history(streamer_name: str) -> Optional[List[Dict[str, Any]]]:
    """Obtém o histórico de seguidores de forma assíncrona."""
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, _sync_get_follower_history, streamer_name)

def _sync_get_user_created_at(streamer_name: str, token: str) -> Optional[str]:
    """Função síncrona para buscar a data de criação da conta na API da Twitch."""
    headers = {
        'Client-ID': settings.TWITCH_CLIENT_ID,
        'Authorization': f'Bearer {token}'
    }
    try:
        url = f'https://api.twitch.tv/helix/users?login={streamer_name}'
        r = requests.get(url, headers=headers, timeout=10)
        if r.status_code == 200:
            data = r.json().get('data', [])
            if data:
                return data[0].get('created_at')
    except Exception as e:
        print(f"Erro ao buscar data de criação da conta de {streamer_name}: {e}")
    return None

async def get_user_created_at(streamer_name: str) -> Optional[str]:
    """Obtém a data de criação da conta na Twitch assincronamente."""
    token = await get_twitch_access_token()
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, _sync_get_user_created_at, streamer_name, token)

def calculate_history_score(history: List[Dict[str, Any]]) -> Tuple[int, str, str]:
    """Calcula e retorna a pontuação de organicidade, justificativa e a cor do status."""
    gains = [day['gained'] for day in history]
    positive_gains = [g for g in gains if g > 0]
    
    score = 10
    reasons = []
    color = 'green'
    
    # 1. Análise de Quedas (Ban Waves)
    if gains:
        min_gain = min(gains)
        if min_gain < -500:
            score -= 8
            reasons.append(f"Queda massiva de seguidores ({min_gain}), indício de purga de bots (Ban Wave)")
        elif min_gain < -200:
            score -= 5
            reasons.append(f"Queda brusca de seguidores ({min_gain})")
    
    # 2. Análise de Picos Anormais
    if positive_gains:
        avg_gain = sum(positive_gains) / len(positive_gains)
        max_gain = max(positive_gains)
        
        # Heurística de Follow Bot
        if max_gain > (avg_gain * 10) and max_gain > 500:
            score -= 7
            reasons.append(f"Pico anormal de seguidores (+{max_gain} em um dia)")
        elif max_gain > (avg_gain * 5) and max_gain > 200:
            score -= 4
            reasons.append(f"Crescimento suspeito (+{max_gain} em um dia)")
    else:
        if not reasons:
            reasons.append("Crescimento neutro ou sem novos seguidores")

    score = max(0, score)
    
    if score <= 4: 
        color = 'red'
    elif score <= 7: 
        color = 'yellow'
        
    reason_str = ", ".join(reasons) if reasons else "Crescimento/histórico aparentemente orgânico"
    return score, reason_str, color

async def analyze_follower_history(streamer_name: str) -> Dict[str, Any]:
    """
    Analisa o histórico de seguidores em busca de picos anormais ou quedas bruscas de seguidores.
    Usa fallback de idade de conta se os dados do SocialBlade não estiverem disponíveis.
    """
    history = await get_follower_history(streamer_name)
    
    if not history:
        # Fallback: Idade da conta Twitch
        created_at = await get_user_created_at(streamer_name)
        if created_at:
            try:
                # Parse created_at "2020-03-23T04:23:12Z"
                created_date = datetime.strptime(created_at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
                now = datetime.now(timezone.utc)
                days_old = (now - created_date).days
                
                if days_old < 15:
                    return {
                        'score': 2, 
                        'reason': 'Sem dados no SocialBlade e conta muito recente (<15 dias)', 
                        'color': 'red'
                    }
                elif days_old < 60:
                    return {
                        'score': 6, 
                        'reason': 'Sem dados no SocialBlade, mas conta nova (<2 meses)', 
                        'color': 'yellow'
                    }
                else:
                    return {
                        'score': 8, 
                        'reason': 'Sem histórico detalhado, mas conta antiga/estabelecida', 
                        'color': 'green'
                    }
            except Exception as e:
                print(f"Erro ao analisar data de criação de {streamer_name}: {e}")
        
        return {
            'score': '-', 
            'reason': 'Sem dados de histórico e erro ao buscar idade da conta', 
            'color': 'yellow'
        }
        
    score, reason_str, color = calculate_history_score(history)
    
    return {
        'score': score,
        'reason': reason_str,
        'color': color
    }
