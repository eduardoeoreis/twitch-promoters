import asyncio
import time
import requests
from collections import Counter
from typing import Dict, Any, List
from app.core.config import settings
from app.services.twitch import get_twitch_access_token

async def is_channel_live(streamer_name: str) -> bool:
    """Verifica se o canal está ao vivo usando a API Helix da Twitch."""
    try:
        token = await get_twitch_access_token()
        headers = {
            'Client-ID': settings.TWITCH_CLIENT_ID,
            'Authorization': f'Bearer {token}'
        }
        url = f'https://api.twitch.tv/helix/streams?user_login={streamer_name}'
        
        # Como o request é síncrono, executamos no thread pool
        loop = asyncio.get_running_loop()
        
        def _fetch():
            return requests.get(url, headers=headers, timeout=10)
            
        r = await loop.run_in_executor(None, _fetch)
        if r.status_code == 200:
            data = r.json().get('data', [])
            return len(data) > 0
    except Exception as e:
        print(f"Erro ao verificar se {streamer_name} está ao vivo: {e}")
    return False

async def analyze_chat(streamer_name: str, viewer_count: int, duration: int = 120) -> Dict[str, Any]:
    """
    Conecta-se ao canal de IRC da Twitch para `streamer_name`, escuta as mensagens por
    `duration` segundos e retorna uma nota entre 0 e 10 baseada no engajamento e organicidade.
    """
    # 0. Verifica se o canal está online
    live = await is_channel_live(streamer_name)
    if not live:
        return {
            'score': '-',
            'reason': 'Canal Offline',
            'color': 'yellow'
        }

    server = 'irc.chat.twitch.tv'
    port = 6667
    
    messages: List[str] = []
    users: List[str] = []
    
    try:
        # Abre conexão assíncrona com o IRC da Twitch
        reader, writer = await asyncio.open_connection(server, port)
        
        # Envia as credenciais anônimas obrigatórias para escuta pública
        writer.write(b"PASS SCHMOOPIIE\n")
        writer.write(b"NICK justinfan12345\n")
        writer.write(f"JOIN #{streamer_name.lower()}\n".encode('utf-8'))
        await writer.drain()
        
    except Exception as e:
        print(f"Erro ao conectar no chat do {streamer_name}: {e}")
        return {
            'score': 5, 
            'color': 'yellow', 
            'reason': f'Erro na conexão com IRC: {str(e)}'
        }

    # Loop de leitura não bloqueante com tempo limite
    start_time = time.time()
    try:
        async def read_irc():
            while True:
                # Lê uma linha por vez do stream assíncrono
                line_bytes = await reader.readline()
                if not line_bytes:
                    break
                
                line = line_bytes.decode('utf-8', errors='ignore')
                if line.startswith('PING'):
                    writer.write(b"PONG\n")
                    await writer.drain()
                elif "PRIVMSG" in line:
                    try:
                        # Formato: :user!user@user.tmi.twitch.tv PRIVMSG #channel :message
                        user = line.split('!', 1)[0][1:]
                        msg = line.split('PRIVMSG', 1)[1].split(':', 1)[1].strip()
                        users.append(user)
                        messages.append(msg)
                    except Exception:
                        pass

        # Executa o loop de leitura com timeout igual à duração solicitada
        await asyncio.wait_for(read_irc(), timeout=duration)
    except asyncio.TimeoutError:
        # Timeout esperado para encerrar a escuta do chat
        pass
    except Exception as e:
        print(f"Erro durante leitura de chat de {streamer_name}: {e}")
    finally:
        try:
            writer.close()
            await writer.wait_closed()
        except Exception:
            pass

    total_msgs = len(messages)
    unique_users = set(users)
    total_users = len(unique_users)
    
    print(f"Análise de Chat [{streamer_name}]: {total_msgs} msgs de {total_users} usuários únicos em {duration}s.")
    
    score = 10.0
    reason_list = []
    viewer_count = int(viewer_count)
    
    # 1. Verificação de Silêncio Total
    if total_msgs == 0:
        if viewer_count > 150:
            score = 2.0
            reason_list.append("Zero mensagens (>150 views)")
        elif viewer_count > 80:
            score = 4.0
            reason_list.append("Zero mensagens (>80 views)")
        elif viewer_count > 30:
            score = 6.0
            reason_list.append("Zero mensagens (>30 views)")
        else:
            score = 8.0
            reason_list.append("Sem mensagens (Normal p/ canal pequeno)")
    else:
        # 2. Diversidade de Usuários (Proporção Usuários Únicos / Total de Mensagens)
        user_ratio = total_users / total_msgs
        if total_msgs >= 10:
            if user_ratio < 0.1:  # Ex: 2 pessoas mandaram 25 mensagens
                score -= 3.0
                reason_list.append("Poucos usuários dominando o chat")
            elif user_ratio < 0.15:
                score -= 1.5
                reason_list.append("Baixa diversidade de usuários")
                
        # 3. Mensagens repetidas (Spam Detection)
        # Ignora comandos (!...) e risadas/termos curtos comuns
        significant_msgs = [
            m.lower() for m in messages 
            if not m.startswith('!') and len(m) > 3 and m.lower() not in ['kkkk', 'kkkkk', 'kkkkkk', 'lol', 'lmao']
        ]
        
        if len(significant_msgs) >= 10:
            unique_msgs = set(significant_msgs)
            msg_ratio = len(unique_msgs) / len(significant_msgs)
            
            if msg_ratio < 0.2:
                score -= 4.0
                reason_list.append("Spam severo detectado (frases repetidas)")
            elif msg_ratio < 0.4:
                score -= 2.0
                reason_list.append("Alto nível de repetição de mensagens")
                
        # 4. Velocidade de Mensagens vs Audiência
        msgs_per_minute = (total_msgs / duration) * 60
        if viewer_count > 200 and msgs_per_minute < 5:
            score -= 3.0
            reason_list.append("Chat excessivamente lento p/ >200 viewers")
        elif viewer_count > 100 and msgs_per_minute < 2:
            score -= 2.0
            reason_list.append("Chat lento p/ >100 viewers")
            
        # 5. Dominância de um único usuário
        if total_msgs >= 10:
            user_counts = Counter(users)
            most_common_user, count = user_counts.most_common(1)[0]
            dominance_ratio = count / total_msgs
            if dominance_ratio > 0.8:
                score -= 2.0
                reason_list.append("Um único usuário domina mais de 80% do chat")
                
        # Bônus por chat orgânico ativo
        if user_ratio >= 0.4 and total_users >= 4:
            score += 1.0
            reason_list.append("Chat ativo e orgânico")

    # Limita nota no range [0.0, 10.0]
    score = max(0.0, min(10.0, score))
    # Mantém float com 1 casa decimal
    score = round(score, 1)
    
    if not reason_list:
        reason = "Chat aparentemente orgânico"
    else:
        reason = ", ".join(reason_list)
        
    if score <= 3:
        color = 'red'
    elif score <= 6:
        color = 'yellow'
    else:
        color = 'green'
        
    return {
        'score': score,
        'color': color,
        'reason': reason,
        'messages': total_msgs,
        'users': total_users
    }

def calculate_final_score(chat_result: Dict[str, Any], hist_result: Dict[str, Any]) -> Dict[str, Any]:
    """
    Calcula a nota combinada do streamer unindo chat e histórico com pesos ajustados.
    Ponderação: Histórico de seguidores (55%) + Chat ao vivo (45%).
    Trata cenários como canais offline e históricos zerados.
    """
    chat_score = chat_result.get('score')
    hist_score = hist_result.get('score')
    
    is_offline = str(chat_score) == '-'
    hist_unavailable = str(hist_score) == '-' or hist_score is None
    
    reasons = []
    
    # Caso 1: offline + histórico ok
    if is_offline and not hist_unavailable:
        hist_val = float(hist_score)
        final = (hist_val * 0.70) + (7.0 * 0.30)
        reasons.append(f"Canal offline — nota baseada no histórico ({hist_val:.1f})")
    
    # Caso 2: histórico indisponível + chat ok
    elif hist_unavailable and not is_offline:
        chat_val = float(chat_score)
        final = (chat_val * 0.70) + (7.0 * 0.30)
        reasons.append(f"Histórico indisponível — nota baseada no chat ({chat_val:.1f})")
    
    # Caso 3: offline + histórico indisponível
    elif is_offline and hist_unavailable:
        final = 5.0
        reasons.append("Canal offline e histórico indisponível — nota neutra")
    
    # Caso 4: tudo disponível
    else:
        chat_val = float(chat_score)
        hist_val = float(hist_score)
        
        weighted = (hist_val * 0.55) + (chat_val * 0.45)
        
        # Bônus por concordância positiva
        if hist_val >= 8 and chat_val >= 7:
            weighted = min(10.0, weighted + 0.5)
            reasons.append(f"Chat ({chat_val:.1f}) e Histórico ({hist_val:.1f}) ambos orgânicos ✅")
        # Penalidade por concordância negativa
        elif hist_val <= 3 and chat_val <= 3:
            weighted = max(0.0, weighted - 0.5)
            reasons.append(f"Chat ({chat_val:.1f}) e Histórico ({hist_val:.1f}) ambos suspeitos ⚠️")
        else:
            reasons.append(f"Chat: {chat_val:.1f} | Histórico: {hist_val:.1f}")
        
        final = weighted
    
    final = round(max(0.0, min(10.0, final)), 1)
    
    if final <= 3:
        color = 'red'
        label = '🔴 Suspeito'
    elif final <= 6:
        color = 'yellow'
        label = '🟡 Moderado'
    else:
        color = 'green'
        label = '🟢 Orgânico'
    
    return {
        'score': final,
        'color': color,
        'label': label,
        'reason': " | ".join(reasons)
    }
