from fastapi import APIRouter, HTTPException, status
from app.schemas.audit import AuditInput, AuditResponse
from app.services.chat_analyzer import analyze_chat, calculate_final_score
from app.services.socialblade import analyze_follower_history
from app.services.sheets import update_streamer_score_in_sheet

router = APIRouter()

@router.post("/audit_channel", response_model=AuditResponse, status_code=status.HTTP_200_OK)
async def api_audit_channel(payload: AuditInput):
    """
    Audita o chat e o histórico de um streamer específico.
    Calcula uma nota de organicidade (0-10) e salva os resultados
    nas respectivas colunas da planilha do Google Sheets.
    """
    if not payload.streamer_name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="O nome do streamer é obrigatório."
        )
        
    try:
        # 1. Analisa o chat IRC de forma assíncrona
        chat_resultado = await analyze_chat(
            streamer_name=payload.streamer_name,
            viewer_count=payload.viewer_count,
            duration=payload.duration
        )
        
        # 2. Analisa o histórico de seguidores no SocialBlade
        hist_resultado = await analyze_follower_history(
            streamer_name=payload.streamer_name
        )
        
        # 3. Calcula a nota final ponderada
        final_resultado = calculate_final_score(chat_resultado, hist_resultado)
        
        # 4. Salva a auditoria na planilha (usando run_in_executor por baixo dos panos)
        await update_streamer_score_in_sheet(
            streamer_name=payload.streamer_name,
            chat_score=chat_resultado.get('score'),
            chat_reason=chat_resultado.get('reason', ''),
            hist_score=hist_resultado.get('score'),
            hist_reason=hist_resultado.get('reason', ''),
            final_score=final_resultado.get('score'),
            final_reason=final_resultado.get('reason', '')
        )
        
        return AuditResponse(
            success=True,
            chat=chat_resultado,
            history=hist_resultado,
            final=final_resultado
        )
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao auditar o canal {payload.streamer_name}: {str(e)}"
        )
