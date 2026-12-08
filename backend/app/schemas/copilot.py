from typing import Any

from pydantic import BaseModel, Field, field_validator


class CopilotRunRequest(BaseModel):
    raw_input: str = Field(min_length=1)
    input_type: str = Field(default="text", min_length=1)
    extracted_data: dict[str, Any] = Field(default_factory=dict)

    @field_validator("raw_input")
    @classmethod
    def validate_raw_input(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("raw_input cannot be empty")
        return cleaned


class CopilotApproveRequest(BaseModel):
    thread_id: str = Field(min_length=1)
    approved: bool

    @field_validator("thread_id")
    @classmethod
    def validate_thread_id(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("thread_id cannot be empty")
        return cleaned


class ApprovalDetails(BaseModel):
    message: str
    intent: str
    extracted_data: dict[str, Any] = Field(default_factory=dict)


class CopilotResponse(BaseModel):
    thread_id: str
    intent: str | None = None
    status: str
    requires_approval: bool = False
    response: str | None = None
    approval_details: ApprovalDetails | None = None
    validation_errors: list[str] = Field(default_factory=list)
    execution_result: dict[str, Any] | None = None
