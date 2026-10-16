from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class DetectionCreate(BaseModel):
    input_type: Literal["email", "url"]
    content: str = Field(min_length=1, max_length=100_000)
    subject: str | None = Field(default=None, max_length=1_000)

    @field_validator("content")
    @classmethod
    def validate_content(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Content must not be empty.")
        return value

    @field_validator("subject")
    @classmethod
    def clean_subject(cls, value: str | None) -> str | None:
        return value.strip() if value else None


class DetectionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    input_type: str
    content: str
    prediction: str
    risk_score: float = Field(ge=0.0, le=1.0)
    model_version: str
    created_at: datetime
