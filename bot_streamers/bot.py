import os
import re
import requests
import gspread
import socket
import time
from google.oauth2.service_account import Credentials
from dotenv import load_dotenv
from curl_cffi import requests as cffi_requests

# Carregar variáveis de ambiente
load_dotenv()

# --- Configurações Twitch ---
TWITCH_CLIENT_ID = os.getenv('TWITCH_CLIENT_ID')
TWITCH_CLIENT_SECRET = os.getenv('TWITCH_CLIENT_SECRET')
TWITCH_ACCESS_TOKEN = os.getenv('TWITCH_ACCESS_TOKEN')

# --- Configurações Google Sheets ---
# O arquivo credentials.json deve estar na mesma pasta
SCOPES = [
    'https://www.googleapis.com/auth/spreadsheets',
    'https://www.googleapis.com/auth/drive'
]
CREDENTIALS_FILE = 'credentials.json'
SPREADSHEET_ID = os.getenv('SPREADSHEET_ID')

# Mapeamento de nomes amigáveis para os nomes exatos usados na API da Twitch
GAME_NAMES_MAP = {
    "Counter-Strike": "Counter-Strike",
    "Just Chatting": "Just Chatting",
    "Slots & Casino": "Slots & Casino",
    "VALORANT": "VALORANT",
    "Minecraft": "Minecraft",
    "Dota 2": "Dota 2",
    "IRL": "IRL",
    "Grand Theft Auto V": "Grand Theft Auto V",
    "League of Legends": "League of Legends",
    "PUBG: BATTLEGROUNDS": "PUBG: BATTLEGROUNDS",
    "Fortnite": "Fortnite",
    "Apex Legends": "Apex Legends",
    "EA Sports FC 25": "EA Sports FC 25",
    "Call of Duty: Warzone": "Call of Duty: Warzone",
    "Overwatch 2": "Overwatch 2",
    "Tom Clancy's Rainbow Six Siege": "Tom Clancy's Rainbow Six Siege",
}

def get_twitch_access_token():
    """Gera um token de acesso da Twitch usando Client ID e Secret."""
    if TWITCH_ACCESS_TOKEN:
        return TWITCH_ACCESS_TOKEN
        
    url = 'https://id.twitch.tv/oauth2/token'
    params = {
        'client_id': TWITCH_CLIENT_ID,
        'client_secret': TWITCH_CLIENT_SECRET,
        'grant_type': 'client_credentials'
    }
    response = requests.post(url, params=params)
    data = response.json()
    if 'access_token' in data:
        return data['access_token']
    else:
        raise Exception(f"Erro ao obter token da Twitch: {data}")

def get_game_id(headers, game_name):
    """Busca o ID do jogo na Twitch."""
    url = f'https://api.twitch.tv/helix/games?name={game_name}'
    response = requests.get(url, headers=headers)
    data = response.json()
    if data['data']:
        return data['data'][0]['id']
    return None

def extract_contacts(text):
    """Extrai contatos detalhados da bio e dos painéis do streamer."""
    if not text:
        return "Nenhum"
        
    text_lower = text.lower()
    contacts = []
    
    # 1. Emails
    emails = re.findall(r'[\w\.-]+@[\w\.-]+\.\w+', text)
    if emails:
        # Pega apenas e-mails únicos e ignora emails falsos comuns se houver
        valid_emails = [e for e in set(emails) if not e.endswith(('.png', '.jpg', '.jpeg', '.gif'))]
        if valid_emails:
            contacts.append(f"Email: {', '.join(valid_emails)}")
        
    # 2. Links/Handles específicos extraídos via Regex
    links = []
    
    # Discord
    discord = re.findall(r'(?:discord\.gg/|discord\.com/invite/)([a-zA-Z0-9-]+)', text, re.IGNORECASE)
    if discord:
        links.append(f"Discord: discord.gg/{discord[0]}")
    else:
        # Tenta achar tags antigas ex: Gau#1234
        discord_tag = re.findall(r'([a-zA-Z0-9_]{3,32}#[0-9]{4})', text)
        if discord_tag:
             links.append(f"Discord: {discord_tag[0]}")
             
    # Instagram
    insta = re.findall(r'(?:instagram\.com/)([a-zA-Z0-9_\.]+)', text, re.IGNORECASE)
    if insta:
        links.append(f"Insta: @{insta[0]}")
        
    # Twitter / X
    twitter = re.findall(r'(?:twitter\.com/|x\.com/)([a-zA-Z0-9_]+)', text, re.IGNORECASE)
    if twitter:
        links.append(f"X: @{twitter[0]}")
        
    # Telegram
    telegram = re.findall(r'(?:t\.me/)([a-zA-Z0-9_]+)', text, re.IGNORECASE)
    if telegram:
        links.append(f"Telegram: t.me/{telegram[0]}")
        
    # Linktree / Site
    sites = re.findall(r'(?:linktr\.ee/|beacons\.ai/)([a-zA-Z0-9_\.]+)', text, re.IGNORECASE)
    if sites:
        links.append(f"Links: {sites[0]}")
        
    if links:
        contacts.append(" | ".join(links))
        
    # 3. Fallback: Se não achou links exatos, mas a pessoa citou a rede social e colocou um @ solto
    if not links:
        redes = []
        if 'instagram' in text_lower or 'insta ' in text_lower or 'ig:' in text_lower:
            redes.append("Insta")
        if 'twitter' in text_lower or ' x ' in text_lower:
            redes.append("X")
        if 'telegram' in text_lower:
            redes.append("Telegram")
        if 'discord' in text_lower or 'dc:' in text_lower:
            redes.append("Discord")
            
        arrobas = re.findall(r'(?<!\S)@\w+(?!\.\w+)', text)
        
        if redes and arrobas:
            contacts.append(f"{'/'.join(redes)}: {', '.join(list(set(arrobas))[:2])}")
        elif redes:
            contacts.append(f"Redes citadas: {', '.join(redes)}")
            
    # Se não achou nada específico mas tem palavra contato
    if not contacts:
        contatos_keyword = re.findall(r'(?i)contato[^\n\.]{0,30}', text)
        if contatos_keyword:
            contacts.append(f"Info: {contatos_keyword[0].strip()}")
        
    if contacts:
        return " | ".join(contacts)
    return "Nenhum link/contato encontrado"

def get_streamer_panels_text(streamer_name):
    """Busca os painéis e redes sociais do canal via GraphQL (público) para extrair links."""
    client_id = 'kimne78kx3ncx6brgo4mv6wki5h1ko' # ID público do web client da Twitch
    query = '''
    query {
        user(login: "%s") {
            channel {
                socialMedias {
                    url
                }
            }
            panels {
                __typename
                ... on DefaultPanel {
                    description
                    linkURL
                }
            }
        }
    }
    ''' % streamer_name
    
    headers = {
        'Client-ID': client_id,
        'Content-Type': 'application/json'
    }
    
    try:
        response = requests.post('https://gql.twitch.tv/gql', headers=headers, json={'query': query}, timeout=5)
        if response.status_code == 200:
            data = response.json()
            user_data = data.get('data', {}).get('user') or {}
            
            panels = user_data.get('panels') or []
            socials = (user_data.get('channel') or {}).get('socialMedias') or []
            
            panel_texts = []
            
            # Links sociais do novo layout da Twitch (lateral do Sobre)
            for s in socials:
                url = s.get('url')
                if url:
                    panel_texts.append(url)
                    
            # Painéis tradicionais
            for p in panels:
                if p.get('__typename') == 'DefaultPanel':
                    desc = p.get('description') or ""
                    link = p.get('linkURL') or ""
                    panel_texts.append(f"{desc} {link}")
            
            return " ".join(panel_texts)
    except Exception as e:
        print(f"Erro ao buscar painéis/redes de {streamer_name}: {e}")
        
    return ""

def get_streamer_bio(headers, user_id):
    """Busca a biografia (descrição) do streamer na Twitch."""
    url = f'https://api.twitch.tv/helix/users?id={user_id}'
    response = requests.get(url, headers=headers)
    data = response.json()
    if data['data']:
        return data['data'][0]['description']
    return ""

def analyze_chat(streamer_name, viewer_count, duration=15):
    """
    Connects to the Twitch IRC channel for `streamer_name`, listens for `duration` seconds,
    and returns a score between 0 and 10 based on chat engagement.
    """
    
    # 0. Check if channel is live
    token = get_twitch_access_token()
    headers = {
        'Client-ID': TWITCH_CLIENT_ID,
        'Authorization': f'Bearer {token}'
    }
    try:
        r = requests.get(f'https://api.twitch.tv/helix/streams?user_login={streamer_name}', headers=headers)
        if r.status_code == 200:
            data = r.json().get('data', [])
            if not data:
                return {
                    'score': '-',
                    'reason': 'Canal Offline',
                    'color': 'yellow'
                }
    except Exception as e:
        print(f"Erro ao verificar se {streamer_name} está live: {e}")

    server = 'irc.chat.twitch.tv'
    port = 6667
    
    sock = socket.socket()
    try:
        sock.settimeout(duration)
        sock.connect((server, port))
        # Usa token anônimo para leitura do chat (sem necessidade de OAuth)
        sock.send(f"PASS SCHMOOPIIE\n".encode('utf-8'))
        sock.send(f"NICK justinfan12345\n".encode('utf-8'))
        sock.send(f"JOIN #{streamer_name.lower()}\n".encode('utf-8'))
    except Exception as e:
        print(f"Erro ao conectar no chat do {streamer_name}: {e}")
        return {'score': 5, 'color': 'yellow', 'reason': 'Erro na conexão'}

    start_time = time.time()
    messages = []
    users = []
    
    sock.settimeout(1.0)
    
    while time.time() - start_time < duration:
        try:
            resp = sock.recv(2048).decode('utf-8', errors='ignore')
            if resp.startswith('PING'):
                sock.send("PONG\n".encode('utf-8'))
            elif len(resp) > 0:
                lines = resp.split('\r\n')
                for line in lines:
                    if "PRIVMSG" in line:
                        try:
                            user = line.split('!', 1)[0][1:]
                            msg = line.split('PRIVMSG', 1)[1].split(':', 1)[1].strip()
                            users.append(user)
                            messages.append(msg)
                        except:
                            pass
        except socket.timeout:
            continue
        except Exception as e:
            break
            
    sock.close()
    
    total_msgs = len(messages)
    unique_users = set(users)
    total_users = len(unique_users)
    
    print(f"Chat Analysis [{streamer_name}]: {total_msgs} mensagens de {total_users} usuários únicos em {duration}s.")
    
    score = 10
    reason_list = []
    
    viewer_count = int(viewer_count)
    
    # 1. Total Silence Check
    if total_msgs == 0:
        if viewer_count > 150:
            score = 2
            reason_list.append("Zero mensagens (>150 views)")
        elif viewer_count > 80:
            score = 4
            reason_list.append("Zero mensagens (>80 views)")
        elif viewer_count > 30:
            score = 6
            reason_list.append("Zero mensagens (>30 views)")
        else:
            score = 8
            reason_list.append("Sem mensagens (Normal p/ canal pequeno)")
    else:
        # 2. Unique Users vs Total Messages Ratio (Chatter Diversity)
        # Em chats reais, poucas pessoas mandam muitas mensagens.
        user_ratio = total_users / total_msgs
        if total_msgs >= 10:
            if user_ratio < 0.1: # Ex: 2 pessoas mandaram 20 mensagens
                score -= 3
                reason_list.append("Poucos usuários dominando o chat")
            elif user_ratio < 0.15:
                score -= 1.5
                reason_list.append("Baixa diversidade de usuários")
                
        # 3. Message Repetition (Spam Detection)
        # Ignora mensagens curtas (kkkk, lol) e comandos
        significant_msgs = [m.lower() for m in messages if not m.startswith('!') and len(m) > 3 and m.lower() not in ['kkkk', 'kkkkk', 'kkkkkk', 'lol', 'lmao']]
        
        if len(significant_msgs) >= 10:
            unique_msgs = set(significant_msgs)
            msg_ratio = len(unique_msgs) / len(significant_msgs)
            
            if msg_ratio < 0.2:
                score -= 4
                reason_list.append("Spam severo detectado (frase repetida)")
            elif msg_ratio < 0.4:
                score -= 2
                reason_list.append("Alto nível de repetição no chat")
                
        # 4. Message Rate vs Viewers
        msgs_per_minute = (total_msgs / duration) * 60
        if viewer_count > 200 and msgs_per_minute < 5:
            score -= 3
            reason_list.append("Chat muito lento p/ >200 viewers")
        elif viewer_count > 100 and msgs_per_minute < 2:
            score -= 2
            reason_list.append("Chat lento p/ >100 viewers")
            
        # 5. User dominance check
        from collections import Counter
        if total_msgs >= 10:
            user_counts = Counter(users)
            most_common_user, count = user_counts.most_common(1)[0]
            dominance_ratio = count / total_msgs
            if dominance_ratio > 0.8:
                score -= 2
                reason_list.append(f"Um usuário domina >80% do chat")
                
        # Bônus se tem bastante gente diferente interagindo
        if user_ratio >= 0.4 and total_users >= 4:
            score += 1
            reason_list.append("Chat ativo e orgânico")

    score = max(0, min(10, score))
    # Arredondar para manter visual limpo
    score = int(score) if score.is_integer() else round(score, 1)
    
    if not reason_list:
        reason = "Chat aparentemente orgânico"
    else:
        reason = ", ".join(reason_list)
        
    # Limiares de cor mais permissivos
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

def calculate_final_score(chat_result, hist_result):
    """
    Calcula a nota final de organicidade do streamer combinando chat + histórico.
    
    Pesos:
    - Histórico de seguidores: 55% (base mais sólida e difícil de falsificar)
    - Chat ao vivo: 45% (indicativo forte mas pode variar por timing)
    
    Casos especiais tratados:
    - Canal offline: o peso do chat é zerado e transferido para o histórico
    - Histórico sem dados: o peso é todo transferido pro chat
    - Score mínimo garantido para evitar penalizar injustamente
    """
    chat_score = chat_result.get('score', None)
    hist_score = hist_result.get('score', None)
    
    is_offline = str(chat_score) == '-'
    hist_unavailable = str(hist_score) == '-' or hist_score is None
    
    reasons = []
    
    # Caso 1: offline + histórico ok
    if is_offline and not hist_unavailable:
        hist_score = float(hist_score)
        # Dá o peso total pro histórico e considera o offline neutro (7)
        final = (hist_score * 0.70) + (7.0 * 0.30)
        reasons.append(f"Canal offline — nota baseada no histórico ({hist_score:.1f})")
    
    # Caso 2: histórico indisponível + chat ok
    elif hist_unavailable and not is_offline:
        chat_score = float(chat_score)
        final = (chat_score * 0.70) + (7.0 * 0.30)
        reasons.append(f"Histórico indisponível — nota baseada no chat ({chat_score:.1f})")
    
    # Caso 3: offline + histórico indisponível
    elif is_offline and hist_unavailable:
        final = 5.0
        reasons.append("Canal offline e histórico indisponível — nota neutra")
    
    # Caso 4: tudo disponível (normal)
    else:
        chat_score = float(chat_score)
        hist_score = float(hist_score)
        
        # Peso maior para o histórico (mais confiável)
        weighted = (hist_score * 0.55) + (chat_score * 0.45)
        
        # Aplica bônus ou penalidade por concordância entre as métricas
        # Se os dois estão altos (orgânico em tudo), dá um leve bônus
        if hist_score >= 8 and chat_score >= 7:
            weighted = min(10, weighted + 0.5)
            reasons.append(f"Chat ({chat_score:.1f}) + Histórico ({hist_score:.1f}) ambos orgânicos ✅")
        # Se os dois estão baixos (problemático em tudo), penaliza mais
        elif hist_score <= 3 and chat_score <= 3:
            weighted = max(0, weighted - 0.5)
            reasons.append(f"Chat ({chat_score:.1f}) + Histórico ({hist_score:.1f}) ambos suspeitos ⚠️")
        else:
            reasons.append(f"Chat: {chat_score:.1f} | Histórico: {hist_score:.1f}")
        
        final = weighted
    
    final = round(max(0, min(10, final)), 1)
    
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

def connect_google_sheets():
    """Conecta ao Google Sheets e abre a planilha existente usando o ID."""
    if not SPREADSHEET_ID:
        raise Exception("SPREADSHEET_ID não está configurado no .env")
        
    credentials = Credentials.from_service_account_file(CREDENTIALS_FILE, scopes=SCOPES)
    client = gspread.authorize(credentials)
    
    try:
        spreadsheet = client.open_by_key(SPREADSHEET_ID)
        worksheet = spreadsheet.sheet1
        
        # Se estiver vazia, adiciona os cabeçalhos
        existing_values = worksheet.get_all_values()
        if len(existing_values) == 0:
            worksheet.append_row(["Nome do Streamer", "Média de Views", "Contato", "URL", "Nota Chat", "Motivo Chat", "Nota Histórico", "Motivo Histórico", "⭐ Nota Final"])
            existing_names = set()
        else:
            # Pega a coluna 0 (Nome) ignorando o cabeçalho
            existing_names = set(row[0].lower() for row in existing_values[1:] if row)
            
        print(f"Planilha conectada! {len(existing_names)} nomes já cadastrados.")
    except Exception as e:
        print(f"Erro ao acessar a planilha: {e}")
        raise
        
    return worksheet, spreadsheet, existing_names

def update_streamer_score_in_sheet(streamer_name, chat_score, chat_reason, hist_score=None, hist_reason=None, final_score=None, final_reason=None):
    """Atualiza as notas do streamer na planilha, incluindo nota final."""
    try:
        worksheet, _, _ = connect_google_sheets()
        cell = worksheet.find(streamer_name, in_column=1)
        if cell:
            if chat_score is not None:
                worksheet.update_cell(cell.row, 5, str(chat_score))
                worksheet.update_cell(cell.row, 6, chat_reason)
            if hist_score is not None:
                worksheet.update_cell(cell.row, 7, str(hist_score))
                worksheet.update_cell(cell.row, 8, hist_reason)
            if final_score is not None:
                worksheet.update_cell(cell.row, 9, str(final_score))
                worksheet.update_cell(cell.row, 10, final_reason)
            print(f"[{streamer_name}] Notas atualizadas na planilha.")
        else:
            print(f"[{streamer_name}] Não encontrado na planilha para atualizar a nota.")
    except Exception as e:
        print(f"Erro ao atualizar planilha para {streamer_name}: {e}")

# ── Análise de Histórico de Seguidores (SocialBlade) ───────────────────────

def get_follower_history(streamer_name):
    """Busca o histórico de seguidores no SocialBlade usando curl_cffi."""
    try:
        url = f"https://socialblade.com/twitch/user/{streamer_name}"
        r = cffi_requests.get(url, impersonate="chrome110")
        if r.status_code != 200:
            return None
            
        # Procura pelos dados de "followers" no JSON da página
        matches = re.findall(r'"date":"([^"]+)","followers":(\d+)', r.text)
        if not matches:
            return None
            
        history = []
        for i in range(1, len(matches)):
            date = matches[i][0]
            diff = int(matches[i][1]) - int(matches[i-1][1])
            history.append({'date': date, 'gained': diff, 'total': int(matches[i][1])})
            
        return history
    except Exception as e:
        print(f"Erro ao buscar histórico de {streamer_name}: {e}")
        return None

def get_user_created_at(streamer_name):
    """Busca a data de criação da conta da Twitch como fallback."""
    token = get_twitch_access_token()
    headers = {
        'Client-ID': TWITCH_CLIENT_ID,
        'Authorization': f'Bearer {token}'
    }
    try:
        r = requests.get(f'https://api.twitch.tv/helix/users?login={streamer_name}', headers=headers)
        if r.status_code == 200:
            data = r.json().get('data', [])
            if data:
                return data[0].get('created_at')
    except Exception as e:
        print(f"Erro ao buscar data de criação de {streamer_name}: {e}")
    return None

def analyze_follower_history(streamer_name):
    """Analisa o histórico em busca de picos anormais ou quedas bruscas de seguidores."""
    history = get_follower_history(streamer_name)
    
    if not history:
        # Fallback: Idade da conta
        created_at = get_user_created_at(streamer_name)
        if created_at:
            from datetime import datetime, timezone
            # Parse created_at "2020-03-23T04:23:12Z"
            created_date = datetime.strptime(created_at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
            now = datetime.now(timezone.utc)
            days_old = (now - created_date).days
            
            if days_old < 15:
                return {'score': 2, 'reason': 'Sem dados no SocialBlade e conta MUITO recente (<15 dias)', 'color': 'red'}
            elif days_old < 60:
                return {'score': 6, 'reason': 'Sem dados no SocialBlade, mas conta nova (<2 meses)', 'color': 'yellow'}
            else:
                return {'score': 8, 'reason': 'Sem histórico detalhado, mas conta é antiga/estabelecida', 'color': 'green'}
        
        return {'score': '-', 'reason': 'Sem dados de histórico e erro ao buscar idade', 'color': 'yellow'}
        
    gains = [day['gained'] for day in history]
    positive_gains = [g for g in gains if g > 0]
    
    score = 10
    reasons = []
    color = 'green'
    
    # 1. Análise de Quedas (Ban Waves)
    min_gain = min(gains)
    if min_gain < -500:
        score -= 8
        reasons.append(f"Queda massiva de seguidores ({min_gain}), indício de purga de bots (Ban Wave)")
    elif min_gain < -200:
        score -= 5
        reasons.append(f"Queda brusca de seguidores ({min_gain})")
    
    # 2. Análise de Picos
    if positive_gains:
        avg_gain = sum(positive_gains) / len(positive_gains)
        max_gain = max(positive_gains)
        
        # Heurística de Follow Bot / Pico anormal
        if max_gain > (avg_gain * 10) and max_gain > 500:
            score -= 7
            reasons.append(f"Pico anormal de seguidores (+{max_gain} em um dia)")
        elif max_gain > (avg_gain * 5) and max_gain > 200:
            score -= 4
            reasons.append(f"Crescimento suspeito (+{max_gain} em um dia)")
    else:
        if len(reasons) == 0:
            reasons.append("Crescimento neutro ou negativo")

    if score < 0: score = 0
    
    if score <= 4: color = 'red'
    elif score <= 7: color = 'yellow'
    
    reason_str = ", ".join(reasons) if reasons else "Crescimento/histórico aparentemente orgânico"
    
    return {
        'score': score,
        'reason': reason_str,
        'color': color
    }

def run_bot(min_views, max_views, game_name="Counter-Strike"):
    # Resolve o nome exato para a API da Twitch
    twitch_game_name = GAME_NAMES_MAP.get(game_name, game_name)
    print(f"Iniciando Bot | Jogo: {twitch_game_name} | Views: {min_views} - {max_views}")
    
    # 1. Autenticação na Twitch
    print("Autenticando na Twitch...")
    token = get_twitch_access_token()
    headers = {
        'Client-ID': TWITCH_CLIENT_ID,
        'Authorization': f'Bearer {token}'
    }
    
    # 2. Busca do ID do Jogo
    game_id = get_game_id(headers, twitch_game_name)
    if not game_id:
        raise Exception(f"Jogo '{twitch_game_name}' não encontrado na Twitch.")
    print(f"ID do jogo '{twitch_game_name}': {game_id}")

    # 3. Autenticação no Google Sheets
    print("Conectando ao Google Sheets...")
    worksheet, spreadsheet, existing_names = connect_google_sheets()
    
    # 4. Buscar Streams
    print(f"Buscando streams com {min_views} a {max_views} espectadores...")
    streams_encontradas = []
    
    url = f'https://api.twitch.tv/helix/streams?game_id={game_id}&first=100'
    has_next = True
    cursor = ""
    
    # Vamos limitar a busca a algumas páginas para não demorar muito
    paginas_para_buscar = 5 
    
    while has_next and paginas_para_buscar > 0:
        paginas_para_buscar -= 1
        page_url = url + f"&after={cursor}" if cursor else url
        response = requests.get(page_url, headers=headers)
        data = response.json()
        
        if 'data' not in data:
            break
            
        for stream in data['data']:
            viewer_count = stream['viewer_count']
            
            # Se já passamos do limite mínimo e os viewers estão caindo, podemos parar
            # (A Twitch retorna as streams ordenadas da maior para a menor)
            if viewer_count < min_views:
                has_next = False
                break
                
            if min_views <= viewer_count <= max_views:
                user_id = stream['user_id']
                user_name = stream['user_name']
                
                # Pular se o streamer já está na planilha (deduplicação)
                if user_name.lower() in existing_names:
                    print(f"Pulando (já existe): {user_name}")
                    continue
                
                print(f"Analisando streamer: {user_name} ({viewer_count} views)")
                
                # Buscar bio + panels para achar contatos
                bio = get_streamer_bio(headers, user_id)
                panels_text = get_streamer_panels_text(user_name)
                full_text = f"{bio} {panels_text}"
                
                contato = extract_contacts(full_text)
                
                if contato in ["Nenhum link/contato encontrado", "Não encontrado", "Nenhum", ""]:
                    print(f"Pulando {user_name} (sem contatos cadastrados)")
                    continue
                
                streams_encontradas.append({
                    'nome': user_name,
                    'views': viewer_count,
                    'contato': contato,
                    'url': f"https://twitch.tv/{user_name}"
                })
        
        # Paginação
        if 'pagination' in data and 'cursor' in data['pagination']:
            cursor = data['pagination']['cursor']
        else:
            has_next = False

    # 5. Salvar na Planilha
    print(f"Total de streamers encontrados no critério: {len(streams_encontradas)}")
    if streams_encontradas:
        print("Salvando no Google Sheets...")
        for stream in streams_encontradas:
            worksheet.append_row([
                stream['nome'], 
                stream['views'], 
                stream['contato'],
                stream['url'],
                "", # Nota Bot
                ""  # Status Bot
            ])
        print("Dados salvos com sucesso!")
        print(f"Acesse a planilha aqui: {spreadsheet.url}")
        print("NOTA: Se a planilha foi criada agora, você precisa abrir o link usando a conta de serviço, ou usar o Google Drive para compartilhá-la com seu email pessoal.")
    else:
        print("Nenhum streamer encontrado neste intervalo de views no momento.")
        
    return streams_encontradas

if __name__ == "__main__":
    run_bot(80, 100)
