from langgraph.types import Command
from ai.graph.business_graph import business_graph

config = {
    "configurable": {
        "thread_id": "approval-test-1"
    }
}

initial_state = {
    "raw_input": "I want to sell 2 Parle-G biscuits",
    "input_type": "text",
    "extracted_data": {
        "product_id": 1,
        "quantity": 2
    }
}

# First run: should pause for approval
result = business_graph.invoke(initial_state, config=config)
print("First run:", result)

assert "__interrupt__" in result
print("Graph successfully paused for approval!")

# Resume after approving
result = business_graph.invoke(
    Command(resume=False),
    config=config
)

print("After rejection:", result)
assert result["status"] == "REJECTED"
assert "execution_result" not in result

print("Approval pause/resume rejection test passed!")