from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel


GenerationType = Literal["exterieur", "interieur"]
GenerationStatus = Literal["queued", "processing", "completed", "failed", "expired"]


class GenerationBase(BaseModel):
    project_id: int
    type: GenerationType
    style: Optional[str] = None
    room_type: Optional[str] = None


class GenerationCreate(GenerationBase):
    input_path: str


class GenerationItem(BaseModel):
    id: int
    project_id: int
    type: GenerationType
    status: GenerationStatus
    input_path: Optional[str] = None
    output_path: Optional[str] = None
    prompt_used: Optional[str] = None
    model_used: Optional[str] = None
    generation_version: Optional[str] = None
    failure_reason: Optional[str] = None
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    duration_seconds: Optional[int] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class GenerationResponse(BaseModel):
    success: bool
    data: GenerationItem

    model_config = {"from_attributes": True}


class GenerationListResponse(BaseModel):
    success: bool
    data: list[GenerationItem]

    model_config = {"from_attributes": True}

