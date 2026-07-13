import asyncio
import re
import requests
from typing import Optional, Dict
from app.core.config import settings

# Cache em memória para os IDs de jogos resolvidos pela API da Twitch
_game_id_cache: Dict[str, str] = {}

# Mapeamento de nomes amigáveis para os nomes exatos na API da Twitch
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

# Variável em memória para guardar o token ativo
_cached_token: Optional[str] = None

def _sync_get_twitch_access_token() -> str:
    """Função síncrona para buscar o token Twitch."""
    global _cached_token
    if settings.TWITCH_ACCESS_TOKEN:
        return settings.TWITCH_ACCESS_TOKEN
    
    if _cached_token:
        return _cached_token

    url = 'https://id.twitch.tv/oauth2/token'
    params = {
        'client_id': settings.TWITCH_CLIENT_ID,
        'client_secret': settings.TWITCH_CLIENT_SECRET,
        'grant_type': 'client_credentials'
    }
    response = requests.post(url, params=params, timeout=10)
    response.raise_for_status()
    data = response.json()
    if 'access_token' in data:
        _cached_token = data['access_token']
        return _cached_token
    else:
        raise Exception(f"Erro ao obter token da Twitch: {data}")

async def get_twitch_access_token() -> str:
    """Wrapper assíncrono para obter o token de acesso da Twitch."""
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, _sync_get_twitch_access_token)

def _sync_get_game_id(headers: dict, game_name: str) -> Optional[str]:
    """Função síncrona para buscar o ID do jogo na Twitch."""
    url = f'https://api.twitch.tv/helix/games?name={game_name}'
    response = requests.get(url, headers=headers, timeout=10)
    response.raise_for_status()
    data = response.json()
    if data.get('data'):
        return data['data'][0]['id']
    return None

async def get_game_id(game_name: str) -> Optional[str]:
    """Obtém o ID do jogo assincronamente (com cache em memória)."""
    global _game_id_cache
    if game_name in _game_id_cache:
        return _game_id_cache[game_name]
        
    token = await get_twitch_access_token()
    headers = {
        'Client-ID': settings.TWITCH_CLIENT_ID,
        'Authorization': f'Bearer {token}'
    }
    loop = asyncio.get_running_loop()
    game_id = await loop.run_in_executor(None, _sync_get_game_id, headers, game_name)
    
    if game_id:
        _game_id_cache[game_name] = game_id
        
    return game_id

def _sync_get_streamer_bio(headers: dict, user_id: str) -> str:
    """Função síncrona para obter a biografia do streamer."""
    url = f'https://api.twitch.tv/helix/users?id={user_id}'
    response = requests.get(url, headers=headers, timeout=10)
    response.raise_for_status()
    data = response.json()
    if data.get('data'):
        return data['data'][0]['description']
    return ""

async def get_streamer_bio(user_id: str) -> str:
    """Obtém a bio do streamer assincronamente."""
    token = await get_twitch_access_token()
    headers = {
        'Client-ID': settings.TWITCH_CLIENT_ID,
        'Authorization': f'Bearer {token}'
    }
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, _sync_get_streamer_bio, headers, user_id)

def _sync_get_streamer_panels_text(streamer_name: str) -> str:
    """Busca os painéis e redes sociais do canal via GraphQL (público) para extrair links."""
    client_id = 'kimne78kx3ncx6brgo4mv6wki5h1ko'  # Client ID público da Twitch Web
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
        response = requests.post('https://gql.twitch.tv/gql', headers=headers, json={'query': query}, timeout=10)
        if response.status_code == 200:
            data = response.json()
            user_data = data.get('data', {}).get('user') or {}
            
            panels = user_data.get('panels') or []
            socials = (user_data.get('channel') or {}).get('socialMedias') or []
            
            panel_texts = []
            
            # Redes sociais no layout do 'Sobre'
            for s in socials:
                url = s.get('url')
                if url:
                    panel_texts.append(url)
                    
            # Painéis tradicionais da live
            for p in panels:
                if p.get('__typename') == 'DefaultPanel':
                    desc = p.get('description') or ""
                    link = p.get('linkURL') or ""
                    panel_texts.append(f"{desc} {link}")
            
            return " ".join(panel_texts)
    except Exception as e:
        print(f"Erro ao buscar painéis/redes de {streamer_name}: {e}")
        
    return ""

async def get_streamer_panels_text(streamer_name: str) -> str:
    """Busca os painéis do streamer assincronamente."""
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, _sync_get_streamer_panels_text, streamer_name)

def extract_contacts(text: str) -> str:
    """Extrai contatos detalhados (Email, Discord, Instagram, etc) usando Regex."""
    if not text:
        return "Nenhum"
        
    text_lower = text.lower()
    contacts = []
    
    # 1. E-mails
    emails = re.findall(r'[\w\.-]+@[\w\.-]+\.\w+', text)
    if emails:
        valid_emails = [e for e in set(emails) if not e.lower().endswith(('.png', '.jpg', '.jpeg', '.gif'))]
        if valid_emails:
            contacts.append(f"Email: {', '.join(valid_emails)}")
        
    # 2. Links ou tags específicos
    links = []
    
    # Discord
    discord = re.findall(r'(?:discord\.gg/|discord\.com/invite/)([a-zA-Z0-9-]+)', text, re.IGNORECASE)
    if discord:
        links.append(f"Discord: discord.gg/{discord[0]}")
    else:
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
        
    # Linktree / Outros agregadores
    sites = re.findall(r'(?:linktr\.ee/|beacons\.ai/)([a-zA-Z0-9_\.]+)', text, re.IGNORECASE)
    if sites:
        links.append(f"Links: {sites[0]}")
        
    if links:
        contacts.append(" | ".join(links))
        
    # 3. Fallback para arrobas soltos com menção a redes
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
            
    if not contacts:
        contatos_keyword = re.findall(r'(?i)contato[^\n\.]{0,30}', text)
        if contatos_keyword:
            contacts.append(f"Info: {contatos_keyword[0].strip()}")
        
    if contacts:
        return " | ".join(contacts)
    return "Nenhum link/contato encontrado"
