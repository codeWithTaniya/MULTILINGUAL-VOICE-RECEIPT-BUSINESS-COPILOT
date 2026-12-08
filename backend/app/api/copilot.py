import sys
import uuid
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException
from langgraph.types import Command

ROOT_DIR = Path(__file__).resolve().parents[3]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ai.graph.business_graph import business_graph
from ai.state.business_state import BusinessState
from app.schemas.copilot import (
    ApprovalDetails,
    CopilotApproveRequest,
    CopilotResponse,
    CopilotRunRequest,
)

router = APIRouter(prefix="/copilot", tags=["Copilot"])


def _build_copilot_response(thread_id: str, result: dict[str, Any]) -> CopilotResponse:
    """Format LangGraph state/interrupt output into a consistent API response."""
    interrupts = result.get("__interrupt__")
    if interrupts:
        interrupt_value = interrupts[0].value
        approval_details = (
            ApprovalDetails(**interrupt_value)
            if isinstance(interrupt_value, dict)
            else None
        )
        return CopilotResponse(
            thread_id=thread_id,
            intent=result.get("intent"),
            status="PENDING_APPROVAL",
            requires_approval=True,
            response=approval_details.message if approval_details else "Approval required.",
            approval_details=approval_details,
            validation_errors=result.get("validation_errors", []),
            execution_result=None,
        )

    return CopilotResponse(
        thread_id=thread_id,
        intent=result.get("intent"),
        status=result.get("status", "UNKNOWN"),
        requires_approval=False,
        response=result.get("response"),
        approval_details=None,
        validation_errors=result.get("validation_errors", []),
        execution_result=result.get("execution_result"),
    )


@router.post("/run", response_model=CopilotResponse)
def run_copilot(payload: CopilotRunRequest):
    thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}
    initial_state: BusinessState = {
        "raw_input": payload.raw_input,
        "input_type": payload.input_type,
        "extracted_data": payload.extracted_data,
    }

    try:
        result = business_graph.invoke(initial_state, config=config)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to execute copilot workflow: {exc}",
        ) from exc

    return _build_copilot_response(thread_id, result)


@router.post("/approve", response_model=CopilotResponse)
def approve_copilot(payload: CopilotApproveRequest):
    config = {"configurable": {"thread_id": payload.thread_id}}

    try:
        snapshot = business_graph.get_state(config)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to inspect workflow state: {exc}",
        ) from exc

    if not snapshot or not snapshot.values:
        raise HTTPException(status_code=404, detail="Thread not found")

    if not snapshot.interrupts:
        raise HTTPException(
            status_code=400,
            detail="Workflow thread is not awaiting approval",
        )

    try:
        result = business_graph.invoke(Command(resume=payload.approved), config=config)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to resume copilot workflow: {exc}",
        ) from exc

    return _build_copilot_response(payload.thread_id, result)
