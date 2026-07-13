# pyrefly: ignore [missing-import]
from datetime import timedelta
from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt

from app.core.config import settings
from app.core.security import verify_password, get_password_hash, create_access_token
from app.schemas.auth import UserRegister, UserLogin, UserResponse, Token, TokenData, UserApprovalRequest

if settings.FAKE_AUTH:
    from app.services.fake_auth import get_user_by_email, create_user, get_all_users, update_user_status
else:
    from app.services.sheets import get_user_by_email, create_user, get_all_users, update_user_status

router = APIRouter()

# Esquema para ler o token do cabeçalho Authorization
# O tokenUrl aponta para o login tradicional
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/auth/login-swagger", auto_error=False)

async def get_current_user(token: str = Depends(oauth2_scheme)) -> Dict[str, Any]:
    """Injeção de dependência para ler e validar o JWT, retornando o usuário correspondente."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Credenciais inválidas ou sessão expirada.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if not token:
        raise credentials_exception

    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
        token_data = TokenData(email=email)
    except JWTError:
        raise credentials_exception

    user = await get_user_by_email(token_data.email)
    if user is None:
        raise credentials_exception
    return user

async def get_current_active_user(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    """Valida se o usuário autenticado está marcado como ativo (liberado pelo admin)."""
    if not current_user.get("is_active"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Sua conta ainda não foi aprovada pelo administrador."
        )
    return current_user

async def get_current_admin_user(current_user: Dict[str, Any] = Depends(get_current_active_user)) -> Dict[str, Any]:
    """Valida se o usuário ativo é administrador."""
    if not current_user.get("is_admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Apenas administradores têm permissão para acessar este recurso."
        )
    return current_user


@router.post("/register", response_model=UserResponse, summary="Registra um novo usuário na aba do Sheets")
async def register(user_in: UserRegister):
    """Cria um novo usuário na aba 'usuarios' da planilha. O usuário inicia com Aprovado=FALSE."""
    existing_user = await get_user_by_email(user_in.email)
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Já existe um usuário cadastrado com este e-mail."
        )
    
    hashed_pw = get_password_hash(user_in.password)
    user_data = await create_user(user_in.email, hashed_pw)
    return UserResponse(
        email=user_data["email"],
        is_active=user_data["is_active"],
        is_admin=user_data["is_admin"],
        created_at=user_data["created_at"],
        allowed_games=user_data.get("allowed_games", [])
    )


@router.post("/login", response_model=Token, summary="Autentica um usuário e emite o token JWT")
async def login(credentials: UserLogin):
    """Faz login e gera o token de acesso. Apenas contas aprovadas recebem acesso."""
    user = await get_user_by_email(credentials.email)
    if not user or not verify_password(credentials.password, user["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="E-mail ou senha incorretos."
        )
    
    if not user["is_active"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Sua conta ainda não foi aprovada pelo administrador."
        )
    
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        subject=user["email"], expires_delta=access_token_expires
    )
    return Token(access_token=access_token, token_type="bearer")


@router.post("/login-swagger", response_model=Token, include_in_schema=False)
async def login_swagger(form_data: Any = Depends()):
    """Endpoint compatível com a UI interativa Swagger do FastAPI."""
    user = await get_user_by_email(form_data.username)
    if not user or not verify_password(form_data.password, user["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="E-mail ou senha incorretos."
        )
    
    if not user["is_active"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Sua conta ainda não foi aprovada pelo administrador."
        )
    
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        subject=user["email"], expires_delta=access_token_expires
    )
    return Token(access_token=access_token, token_type="bearer")


@router.get("/me", response_model=UserResponse, summary="Retorna os dados do perfil do usuário logado")
async def read_current_user(current_user: Dict[str, Any] = Depends(get_current_user)):
    """Retorna as informações do usuário atual (mesmo que ainda esteja inativo)."""
    return UserResponse(
        email=current_user["email"],
        is_active=current_user["is_active"],
        is_admin=current_user["is_admin"],
        created_at=current_user["created_at"],
        allowed_games=current_user.get("allowed_games", [])
    )


# ==========================================
# ROTAS DO PAINEL DE ADMINISTRAÇÃO
# ==========================================

@router.get("/admin/users", response_model=List[UserResponse], summary="Lista todos os usuários registrados")
async def list_registered_users(admin: Dict[str, Any] = Depends(get_current_admin_user)):
    """Retorna a lista de todos os usuários registrados na aba do Sheets (exige privilégios de administrador)."""
    users = await get_all_users()
    return [
        UserResponse(
            email=u["email"],
            is_active=u["is_active"],
            is_admin=u["is_admin"],
            created_at=u["created_at"],
            allowed_games=u.get("allowed_games", [])
        )
        for u in users
    ]


@router.post("/admin/users/{email}/approve", summary="Aprova, suspende ou altera privilégios de um usuário")
async def approve_user(
    email: str, 
    req: UserApprovalRequest, 
    admin: Dict[str, Any] = Depends(get_current_admin_user)
):
    """Atualiza o status de aprovação e permissões do usuário especificado na planilha."""
    user = await get_user_by_email(email)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuário não encontrado."
        )
    
    # Previne que o administrador desative a si próprio por engano
    if email.strip().lower() == admin["email"].strip().lower() and not req.approved:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Você não pode remover a própria aprovação."
        )

    success = await update_user_status(email, req.approved, req.admin, req.allowed_games)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro ao atualizar dados no Google Sheets."
        )
    
    return {"status": "success", "message": f"Usuário {email} atualizado com sucesso."}
