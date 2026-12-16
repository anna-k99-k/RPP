from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ApplicationCreate(BaseModel):
    applicant_name: str = Field(min_length=2, max_length=150)
    email: str = Field(min_length=5, max_length=150)
    phone: str = Field(min_length=5, max_length=30)
    program_name: str = Field(min_length=2, max_length=150)
    total_score: int = Field(ge=0)


class ApplicationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    number: str
    status: str
    applicant_name: str
    email: str
    phone: str
    program_name: str
    total_score: int
    docs_check: str
    score_check: str
    original_submitted: bool
    created_at: datetime
    updated_at: datetime


class ActionRequest(BaseModel):
    comment: str | None = None
    result: str | None = None
    reason: str | None = None


class HistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    application_id: UUID
    action: str
    from_status: str | None
    to_status: str
    actor_role: str
    actor: str
    comment: str | None
    occurred_at: datetime


class ApplicationListResponse(BaseModel):
    items: list[ApplicationResponse]
    total: int
