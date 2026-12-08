
from typing import TypedDict, Any


class BusinessState(TypedDict, total=False):
    raw_input: str
    input_type: str

    intent: str
    extracted_data: dict[str, Any]
    confidence: float

    validation_errors: list[str]
    requires_approval: bool
    approved: bool

    execution_result: dict[str, Any]
    response: str
    status: str
