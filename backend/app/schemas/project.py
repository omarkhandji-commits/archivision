from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel


class ProjectBase(BaseModel):
    name: str
    type: str  # exterieur / interieur
    description: Optional[str] = None


class ProjectCreate(ProjectBase):
    pass


class ProjectItem(ProjectBase):
    id: int
    created_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class ProjectResponse(BaseModel):
    success: bool
    data: ProjectItem

    model_config = {"from_attributes": True}


class ProjectListResponse(BaseModel):
    success: bool
    data: List[ProjectItem]

    model_config = {"from_attributes": True}

