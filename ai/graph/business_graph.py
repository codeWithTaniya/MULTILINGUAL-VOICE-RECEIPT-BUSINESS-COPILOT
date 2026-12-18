
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

from ai.state.business_state import BusinessState
from ai.nodes.intent_detection import detect_intent
from ai.nodes.validation import validate_input
from ai.nodes.approval import human_approval
from ai.nodes.execution import execute_operation
from ai.nodes.response import generate_response


def route_after_validation(state: BusinessState):
    if state.get("validation_errors"):
        return "response"

    # Queries are read-only, so they don't need human approval.
    if state.get("intent") == "QUERY":
        return "execution"

    return "approval"


def route_after_approval(state: BusinessState):
    if state.get("approved") is True:
        return "execution"

    return "response"


def build_business_graph():
    graph = StateGraph(BusinessState)

    graph.add_node("intent_detection", detect_intent)
    graph.add_node("validation", validate_input)
    graph.add_node("approval", human_approval)
    graph.add_node("execution", execute_operation)
    graph.add_node("response", generate_response)

    graph.add_edge(START, "intent_detection")
    graph.add_edge("intent_detection", "validation")

    graph.add_conditional_edges(
        "validation",
        route_after_validation,
        {
            "approval": "approval",
            "execution": "execution",
            "response": "response"
        }
    )

    graph.add_conditional_edges(
        "approval",
        route_after_approval,
        {
            "execution": "execution",
            "response": "response"
        }
    )

    graph.add_edge("execution", "response")
    graph.add_edge("response", END)

    checkpointer = MemorySaver()
    return graph.compile(checkpointer=checkpointer)


business_graph = build_business_graph()
