from pydantic import BaseModel
from typing import Optional

class ClearSheetResponse(BaseModel):
    success: bool
    message: str

class GetStreamersResponse(BaseModel):
    success: bool
    data: list
    message: Optional[str] = None
