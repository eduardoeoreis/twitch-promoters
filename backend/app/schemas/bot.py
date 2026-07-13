from pydantic import BaseModel, Field
from typing import List, Optional

class StreamerBase(BaseModel):
    nome: str
    views: int
    contato: str
    url: str

class StreamerDetail(StreamerBase):
    nota_chat: Optional[str] = ""
    motivo_chat: Optional[str] = ""
    nota_hist: Optional[str] = ""
    motivo_hist: Optional[str] = ""
    nota_final: Optional[str] = ""
    motivo_final: Optional[str] = ""

class BotRunInput(BaseModel):
    min_views: int = Field(default=80, description="Mínimo de visualizações da live", ge=0)
    max_views: int = Field(default=100, description="Máximo de visualizações da live", ge=1)
    game_name: str = Field(default="Counter-Strike", description="Nome da categoria/jogo na Twitch")

class BotRunResponse(BaseModel):
    success: bool
    data: List[StreamerBase]
    message: Optional[str] = None
