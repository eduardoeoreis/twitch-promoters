import asyncio
import requests
from typing import List, Dict, Any
from app.core.config import settings
from app.services.twitch import (
    get_twitch_access_token, 
    get_game_id, 
    get_streamer_bio, 
    get_streamer_panels_text, 
    extract_contacts,
    GAME_NAMES_MAP
)
from app.services.sheets import connect_google_sheets, save_streamers_to_sheet

def _sync_fetch_streams_page(headers: dict, url: str) -> dict:
    """Função síncrona para buscar uma página de transmissões na Twitch Helix."""
    response = requests.get(url, headers=headers, timeout=10)
    response.raise_for_status()
    return response.json()

async def fetch_streams_page(headers: dict, url: str) -> dict:
    """Busca uma página de transmissões de forma assíncrona."""
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, _sync_fetch_streams_page, headers, url)

async def run_bot(min_views: int, max_views: int, game_name: str = "Counter-Strike") -> List[Dict[str, Any]]:
    """
    Executa a varredura de canais na Twitch dentro da categoria e faixa de visualizações.
    Filtra streamers sem contatos, deduplica com cadastros existentes e salva os novos.
    """
    twitch_game_name = GAME_NAMES_MAP.get(game_name, game_name)
    print(f"Iniciando Bot | Jogo: {twitch_game_name} | Views: {min_views} - {max_views}")
    
    # 1. Obtenção do Token de Acesso Twitch
    token = await get_twitch_access_token()
    headers = {
        'Client-ID': settings.TWITCH_CLIENT_ID,
        'Authorization': f'Bearer {token}'
    }
    
    # 2. Obtenção do ID do Jogo
    game_id = await get_game_id(twitch_game_name)
    if not game_id:
        raise Exception(f"Jogo '{twitch_game_name}' não encontrado na Twitch.")
    
    # 3. Conexão com Google Sheets para obter duplicados
    # connect_google_sheets já roda no threadpool
    _, _, existing_names = await connect_google_sheets()
    
    # 4. Busca e paginação das Streams ao Vivo
    streams_found: List[Dict[str, Any]] = []
    base_url = f'https://api.twitch.tv/helix/streams?game_id={game_id}&first=100'
    cursor = ""
    has_next = True
    pages_to_search = 5  # Limite de segurança para evitar loops excessivos
    
    while has_next and pages_to_search > 0:
        pages_to_search -= 1
        page_url = base_url + f"&after={cursor}" if cursor else base_url
        
        try:
            data = await fetch_streams_page(headers, page_url)
        except Exception as e:
            print(f"Erro ao buscar página de streams: {e}")
            break
            
        if 'data' not in data:
            break
            
        for stream in data['data']:
            viewer_count = int(stream['viewer_count'])
            
            # Como o retorno é ordenado do maior ao menor em views,
            # se cairmos abaixo do mínimo, podemos parar de buscar.
            if viewer_count < min_views:
                has_next = False
                break
                
            if min_views <= viewer_count <= max_views:
                user_id = stream['user_id']
                user_name = stream['user_name']
                
                # Deduplicação baseada no nome do streamer (case-insensitive)
                if user_name.lower() in existing_names:
                    print(f"Pulando {user_name} (já cadastrado na planilha)")
                    continue
                
                # Executa buscas paralelas para acelerar o processo da bio + panels
                bio_task = get_streamer_bio(user_id)
                panels_task = get_streamer_panels_text(user_name)
                
                bio, panels_text = await asyncio.gather(bio_task, panels_task)
                
                full_text = f"{bio} {panels_text}"
                contact_info = extract_contacts(full_text)
                
                # Pula streamers que não informaram contatos na bio/painéis
                if contact_info in ["Nenhum link/contato encontrado", "Não encontrado", "Nenhum", ""]:
                    print(f"Pulando {user_name} (sem informações de contato expostas)")
                    continue
                
                streams_found.append({
                    'nome': user_name,
                    'views': viewer_count,
                    'contato': contact_info,
                    'url': f"https://twitch.tv/{user_name}"
                })
        
        # Paginação na API da Twitch
        if 'pagination' in data and 'cursor' in data['pagination']:
            cursor = data['pagination']['cursor']
        else:
            has_next = False
            
    # 5. Salva os novos streamers de forma assíncrona na planilha
    if streams_found:
        await save_streamers_to_sheet(streams_found)
        print(f"Inseridos {len(streams_found)} novos streamers na planilha.")
    else:
        print("Nenhum streamer novo atendeu aos critérios de views/contatos.")
        
    return streams_found
