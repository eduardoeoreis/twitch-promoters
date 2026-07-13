import asyncio
# pyrefly: ignore [missing-import]
# pyrefly: ignore [missing-import]
import gspread
from typing import Tuple, Set, List, Dict, Any, Optional
from concurrent.futures import ThreadPoolExecutor
from google.oauth2.service_account import Credentials
from app.core.config import settings

# ThreadPoolExecutor dedicado com limite de threads para operações I/O do Sheets
_sheets_executor = ThreadPoolExecutor(max_workers=10)

def sanitize_cell_value(val: Any) -> str:
    """Sanitiza strings para evitar a injeção de fórmulas no Google Sheets (removendo prefixo '=')."""
    if val is None:
        return ""
    val_str = str(val)
    if val_str.startswith('='):
        return "'" + val_str  # Previne execução no Sheets escapando com apóstrofo
    return val_str

# Definição de Escopos para a API do Google
SCOPES = [
    'https://www.googleapis.com/auth/spreadsheets',
    'https://www.googleapis.com/auth/drive'
]

# Cabeçalhos padrão para manter consistência
HEADERS = [
    "Nome do Streamer", 
    "Média de Views", 
    "Contato", 
    "URL", 
    "Nota Chat", 
    "Motivo Chat", 
    "Nota Histórico", 
    "Motivo Histórico", 
    "⭐ Nota Final", 
    "Motivo Final"
]

USER_HEADERS = [
    "E-mail",
    "Senha Criptografada",
    "Aprovado",
    "Admin",
    "Data de Cadastro",
    "Categorias Permitidas"
]

def _sync_connect_google_sheets() -> Tuple[gspread.Worksheet, gspread.Spreadsheet, Set[str]]:
    """
    Função síncrona que faz a conexão física com o Google Sheets,
    cria cabeçalhos se a planilha estiver vazia e retorna o conjunto de nomes existentes.
    """
    if not settings.SPREADSHEET_ID:
        raise Exception("SPREADSHEET_ID não está configurado no arquivo .env")
        
    credentials = Credentials.from_service_account_file(settings.CREDENTIALS_FILE, scopes=SCOPES)
    client = gspread.authorize(credentials)
    
    try:
        spreadsheet = client.open_by_key(settings.SPREADSHEET_ID)
        worksheet = spreadsheet.sheet1
        
        existing_values = worksheet.get_all_values()
        if len(existing_values) == 0:
            worksheet.append_row(HEADERS)
            existing_names = set()
        else:
            # Coluna 0 (A) é a coluna de nomes do streamer. Ignora o cabeçalho.
            existing_names = {row[0].lower() for row in existing_values[1:] if row and len(row) > 0}
            
        return worksheet, spreadsheet, existing_names
    except Exception as e:
        print(f"Erro ao conectar na API do Google Sheets: {e}")
        raise

async def connect_google_sheets() -> Tuple[gspread.Worksheet, gspread.Spreadsheet, Set[str]]:
    """Conecta ao Google Sheets assincronamente através de um threadpool."""
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(_sheets_executor, _sync_connect_google_sheets)

def _sync_clear_sheet(worksheet: gspread.Worksheet) -> None:
    """Limpa e reinsere apenas o cabeçalho."""
    worksheet.clear()
    worksheet.append_row(HEADERS)

async def clear_sheet() -> None:
    """Limpa a planilha de forma assíncrona."""
    worksheet, _, _ = await connect_google_sheets()
    loop = asyncio.get_running_loop()
    await loop.run_in_executor(_sheets_executor, _sync_clear_sheet, worksheet)

def _sync_get_all_streamers(worksheet: gspread.Worksheet) -> List[Dict[str, Any]]:
    """Função síncrona para buscar todas as linhas e mapear para lista de dicionários."""
    all_values = worksheet.get_all_values()
    if len(all_values) <= 1:
        return []
        
    rows = all_values[1:]
    streamers = []
    
    for row in rows:
        nome = row[0] if len(row) > 0 else ""
        if not nome.strip():
            continue
            
        streamers.append({
            'nome': nome,
            'views': row[1] if len(row) > 1 else "",
            'contato': row[2] if len(row) > 2 else "",
            'url': row[3] if len(row) > 3 else "",
            'nota_chat': row[4] if len(row) > 4 else "",
            'motivo_chat': row[5] if len(row) > 5 else "",
            'nota_hist': row[6] if len(row) > 6 else "",
            'motivo_hist': row[7] if len(row) > 7 else "",
            'nota_final': row[8] if len(row) > 8 else "",
            'motivo_final': row[9] if len(row) > 9 else ""
        })
    return streamers

async def get_streamers() -> List[Dict[str, Any]]:
    """Recupera todos os streamers da planilha de forma assíncrona."""
    worksheet, _, _ = await connect_google_sheets()
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(_sheets_executor, _sync_get_all_streamers, worksheet)

def _sync_append_streamers(worksheet: gspread.Worksheet, streamers: List[Dict[str, Any]]) -> None:
    """Adiciona novas linhas de streamers na planilha."""
    for s in streamers:
        # Insere dados iniciais. As notas iniciam vazias.
        worksheet.append_row([
            sanitize_cell_value(s['nome']),
            sanitize_cell_value(s['views']),
            sanitize_cell_value(s['contato']),
            sanitize_cell_value(s['url']),
            "", "",  # Nota/Motivo Chat
            "", "",  # Nota/Motivo Histórico
            "", ""   # Nota/Motivo Final
        ])

async def save_streamers_to_sheet(streamers: List[Dict[str, Any]]) -> None:
    """Salva a lista de streamers na planilha assincronamente."""
    if not streamers:
        return
    worksheet, _, _ = await connect_google_sheets()
    loop = asyncio.get_running_loop()
    await loop.run_in_executor(_sheets_executor, _sync_append_streamers, worksheet, streamers)

def _sync_update_streamer_score(
    worksheet: gspread.Worksheet,
    streamer_name: str,
    chat_score: Any, chat_reason: str,
    hist_score: Any, hist_reason: str,
    final_score: Any, final_reason: str
) -> bool:
    """
    Localiza a linha do streamer e atualiza suas colunas de notas.
    Colunas:
    - Col 5: Nota Chat
    - Col 6: Motivo Chat
    - Col 7: Nota Histórico
    - Col 8: Motivo Histórico
    - Col 9: Nota Final
    - Col 10: Motivo Final
    """
    try:
        cell = worksheet.find(streamer_name, in_column=1)
        if cell:
            row = cell.row
            # Para evitar multiplas chamadas lentas de rede de um em um, atualizamos células individuais.
            # Alternativa: atualizar range, mas gspread individual resolve bem o escopo atual.
            if chat_score is not None:
                worksheet.update_cell(row, 5, sanitize_cell_value(chat_score))
                worksheet.update_cell(row, 6, sanitize_cell_value(chat_reason))
            if hist_score is not None:
                worksheet.update_cell(row, 7, sanitize_cell_value(hist_score))
                worksheet.update_cell(row, 8, sanitize_cell_value(hist_reason))
            if final_score is not None:
                worksheet.update_cell(row, 9, sanitize_cell_value(final_score))
                worksheet.update_cell(row, 10, sanitize_cell_value(final_reason))
            return True
        return False
    except Exception as e:
        print(f"Erro ao atualizar pontuação do streamer {streamer_name} na planilha: {e}")
        return False

async def update_streamer_score_in_sheet(
    streamer_name: str,
    chat_score: Any, chat_reason: str,
    hist_score: Any, hist_reason: str,
    final_score: Any, final_reason: str
) -> bool:
    """Atualiza as notas do streamer na planilha de forma assíncrona."""
    worksheet, _, _ = await connect_google_sheets()
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(
        _sheets_executor, 
        _sync_update_streamer_score, 
        worksheet, 
        streamer_name, 
        chat_score, chat_reason, 
        hist_score, hist_reason, 
        final_score, final_reason
    )


# ==========================================
# GESTÃO DE USUÁRIOS (ABA: usuarios)
# ==========================================

def parse_allowed_games(games_str: str) -> List[str]:
    """Auxiliar para converter string do sheets (separada por vírgula) em lista."""
    if not games_str or not games_str.strip():
        return []
    return [x.strip() for x in games_str.split(",") if x.strip()]

def _sync_connect_users_sheet(spreadsheet: gspread.Spreadsheet) -> gspread.Worksheet:
    """Retorna ou cria a aba 'usuarios' na planilha."""
    try:
        return spreadsheet.worksheet("usuarios")
    except gspread.WorksheetNotFound:
        # Colunas: E-mail, Senha Criptografada, Aprovado, Admin, Data de Cadastro, Categorias Permitidas
        worksheet = spreadsheet.add_worksheet(title="usuarios", rows="100", cols="6")
        worksheet.append_row(USER_HEADERS)
        return worksheet

def _sync_get_user_by_email(spreadsheet: gspread.Spreadsheet, email: str) -> Optional[Dict[str, Any]]:
    """Busca um usuário pelo e-mail na aba 'usuarios'."""
    worksheet = _sync_connect_users_sheet(spreadsheet)
    try:
        cell = worksheet.find(email.strip().lower(), in_column=1)
        if cell:
            row_values = worksheet.row_values(cell.row)
            while len(row_values) < 6:
                row_values.append("")
            return {
                "email": row_values[0],
                "hashed_password": row_values[1],
                "is_active": row_values[2].upper() == "TRUE",
                "is_admin": row_values[3].upper() == "TRUE",
                "created_at": row_values[4],
                "allowed_games": parse_allowed_games(row_values[5])
            }
        return None
    except Exception as e:
        print(f"Erro ao buscar usuário {email} no Sheets: {e}")
        return None

def _sync_create_user(spreadsheet: gspread.Spreadsheet, email: str, hashed_pw: str) -> Dict[str, Any]:
    """Cria um novo usuário na aba 'usuarios'."""
    worksheet = _sync_connect_users_sheet(spreadsheet)
    from datetime import datetime
    created_at = datetime.utcnow().isoformat()
    # Novos usuários são criados como inativos e não-admin
    row = [email.strip().lower(), hashed_pw, "FALSE", "FALSE", created_at, ""]
    worksheet.append_row(row)
    return {
        "email": row[0],
        "hashed_password": row[1],
        "is_active": False,
        "is_admin": False,
        "created_at": created_at,
        "allowed_games": []
    }

def _sync_get_all_users(spreadsheet: gspread.Spreadsheet) -> List[Dict[str, Any]]:
    """Busca todos os usuários cadastrados."""
    worksheet = _sync_connect_users_sheet(spreadsheet)
    all_values = worksheet.get_all_values()
    if len(all_values) <= 1:
        return []
    
    users = []
    for row in all_values[1:]:
        if not row or not row[0].strip():
            continue
        while len(row) < 6:
            row.append("")
        users.append({
            "email": row[0],
            "is_active": row[2].upper() == "TRUE",
            "is_admin": row[3].upper() == "TRUE",
            "created_at": row[4],
            "allowed_games": parse_allowed_games(row[5])
        })
    return users

def _sync_update_user_status(
    spreadsheet: gspread.Spreadsheet, 
    email: str, 
    approved: bool, 
    admin: bool, 
    allowed_games: Optional[List[str]] = None
) -> bool:
    """Atualiza o status de aprovação, admin e categorias permitidas de um usuário."""
    worksheet = _sync_connect_users_sheet(spreadsheet)
    try:
        cell = worksheet.find(email.strip().lower(), in_column=1)
        if cell:
            row = cell.row
            worksheet.update_cell(row, 3, "TRUE" if approved else "FALSE")
            worksheet.update_cell(row, 4, "TRUE" if admin else "FALSE")
            if allowed_games is not None:
                games_str = ", ".join(allowed_games)
                worksheet.update_cell(row, 6, sanitize_cell_value(games_str))
            return True
        return False
    except Exception as e:
        print(f"Erro ao atualizar status do usuário {email} no Sheets: {e}")
        return False

# Wrappers assíncronos

async def get_user_by_email(email: str) -> Optional[Dict[str, Any]]:
    """Obtém os dados do usuário assincronamente."""
    _, spreadsheet, _ = await connect_google_sheets()
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(_sheets_executor, _sync_get_user_by_email, spreadsheet, email)

async def create_user(email: str, hashed_pw: str) -> Dict[str, Any]:
    """Cria um novo usuário assincronamente."""
    _, spreadsheet, _ = await connect_google_sheets()
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(_sheets_executor, _sync_create_user, spreadsheet, email, hashed_pw)

async def get_all_users() -> List[Dict[str, Any]]:
    """Recupera todos os usuários assincronamente para administração."""
    _, spreadsheet, _ = await connect_google_sheets()
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(_sheets_executor, _sync_get_all_users, spreadsheet)

async def update_user_status(email: str, approved: bool, admin: bool, allowed_games: Optional[List[str]] = None) -> bool:
    """Atualiza o status de um usuário no Sheets assincronamente."""
    _, spreadsheet, _ = await connect_google_sheets()
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(_sheets_executor, _sync_update_user_status, spreadsheet, email, approved, admin, allowed_games)
