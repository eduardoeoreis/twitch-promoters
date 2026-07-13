from fastapi import APIRouter, Depends
from app.api.endpoints import bot, audit, sheets, auth
from app.api.endpoints.auth import get_current_active_user

api_router = APIRouter()

# Roteador público de autenticação e administração (possui suas próprias dependências internas)
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])

# Roteadores protegidos para o bot, auditoria e planilha
api_router.include_router(
    bot.router, 
    prefix="", 
    tags=["bot"], 
    dependencies=[Depends(get_current_active_user)]
)
api_router.include_router(
    audit.router, 
    prefix="", 
    tags=["audit"], 
    dependencies=[Depends(get_current_active_user)]
)
api_router.include_router(
    sheets.router, 
    prefix="", 
    tags=["sheets"], 
    dependencies=[Depends(get_current_active_user)]
)
