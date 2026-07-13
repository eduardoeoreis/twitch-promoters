from fastapi import APIRouter, HTTPException, status, Depends
from app.schemas.bot import BotRunInput, BotRunResponse
from app.services.bot import run_bot
from app.api.endpoints.auth import get_current_active_user
from typing import Dict, Any

router = APIRouter()

@router.post("/run_bot", response_model=BotRunResponse, status_code=status.HTTP_200_OK)
async def api_run_bot(
    payload: BotRunInput,
    current_user: Dict[str, Any] = Depends(get_current_active_user)
):
    """
    Executa a busca de streamers na Twitch baseando-se no jogo selecionado,
    views mínimas e máximas. Filtra streamers que não tenham contatos na bio
    e insere os novos na planilha do Google Sheets.
    """
    # Validação de categorias permitidas
    allowed = current_user.get("allowed_games", [])
    if allowed and "*" not in allowed:
        # Busca case-insensitive
        requested_game_lower = payload.game_name.strip().lower()
        allowed_lower = [g.strip().lower() for g in allowed]
        if requested_game_lower not in allowed_lower:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Sua conta não tem autorização para realizar buscas na categoria '{payload.game_name}'."
            )

    try:
        resultados = await run_bot(
            min_views=payload.min_views,
            max_views=payload.max_views,
            game_name=payload.game_name
        )
        # Mapeia para o schema de retorno
        return BotRunResponse(success=True, data=resultados)
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Falha ao executar o bot buscador: {str(e)}"
        )
