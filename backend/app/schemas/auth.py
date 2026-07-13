# pyrefly: ignore [missing-import]
from pydantic import BaseModel, Field
from typing import Optional, List

class UserRegister(BaseModel):
    email: str = Field(..., description="Endereço de e-mail do usuário")
    password: str = Field(..., min_length=6, description="A senha deve ter no mínimo 6 caracteres")

class UserLogin(BaseModel):
    email: str
    password: str

class UserResponse(BaseModel):
    email: str
    is_active: bool
    is_admin: bool
    created_at: str
    allowed_games: List[str] = []

    model_config = {
        "from_attributes": True
    }

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    email: Optional[str] = None

class UserApprovalRequest(BaseModel):
    approved: bool
    admin: bool
    allowed_games: Optional[List[str]] = None
