from pydantic import BaseModel, Field
from typing import Optional, Any

class AuditInput(BaseModel):
    streamer_name: str = Field(..., description="Nome de login do streamer na Twitch")
    viewer_count: int = Field(default=0, description="Contagem atual de espectadores")
    duration: int = Field(default=120, description="Tempo de análise do chat em segundos", ge=10, le=1800)

class ScoreResult(BaseModel):
    score: Any  # Pode ser float ou string '-' para indisponível
    color: str
    reason: str
    messages: Optional[int] = None
    users: Optional[int] = None

class FinalScoreResult(BaseModel):
    score: float
    color: str
    label: str
    reason: str

class AuditResponse(BaseModel):
    success: bool
    chat: ScoreResult
    history: ScoreResult
    final: FinalScoreResult
    message: Optional[str] = None
