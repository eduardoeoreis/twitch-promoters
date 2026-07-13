from fastapi import APIRouter, HTTPException, status
from app.schemas.sheets import ClearSheetResponse, GetStreamersResponse
from app.services.sheets import clear_sheet, get_streamers

router = APIRouter()

@router.post("/clear_sheet", response_model=ClearSheetResponse, status_code=status.HTTP_200_OK)
async def api_clear_sheet():
    """Limpa todos os dados da planilha de streamers (mantendo os cabeçalhos)."""
    try:
        await clear_sheet()
        return ClearSheetResponse(
            success=True,
            message="Planilha limpa com sucesso!"
        )
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao limpar a planilha: {str(e)}"
        )

@router.get("/get_streamers", response_model=GetStreamersResponse, status_code=status.HTTP_200_OK)
async def api_get_streamers():
    """Carrega todos os streamers salvos na planilha do Google Sheets."""
    try:
        streamers = await get_streamers()
        return GetStreamersResponse(
            success=True,
            data=streamers
        )
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao obter streamers da planilha: {str(e)}"
        )
