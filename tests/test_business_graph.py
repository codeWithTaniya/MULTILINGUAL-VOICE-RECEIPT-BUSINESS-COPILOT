
import uuid
from ai.graph.business_graph import business_graph


def test_sale_intent():
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}
    result = business_graph.invoke(
        {
            "raw_input": "I want to sell 2 Parle-G biscuits",
            "input_type": "text",
            "extracted_data": {
                "product_id": 1,
                "quantity": 2
            },
            "approved": False
        },
        config=config
    )

    assert result["intent"] == "SALE"
    assert result["status"] == "VALIDATION_PASSED"
    assert "__interrupt__" in result
    assert len(result["__interrupt__"]) == 1

    interrupt_data = result["__interrupt__"][0].value
    assert interrupt_data["intent"] == "SALE"
    assert interrupt_data["message"] == "Approval required for SALE"
    assert interrupt_data["extracted_data"] == {
        "product_id": 1,
        "quantity": 2
    }


def test_payment_intent():
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}
    result = business_graph.invoke(
        {
            "raw_input": "Customer paid 100 rupees",
            "input_type": "text",
            "extracted_data": {
                "sale_id": 1,
                "amount": 100
            },
            "approved": False
        },
        config=config
    )

    assert result["intent"] == "PAYMENT"
    assert result["status"] == "VALIDATION_PASSED"
    assert "__interrupt__" in result
    assert len(result["__interrupt__"]) == 1

    interrupt_data = result["__interrupt__"][0].value
    assert interrupt_data["intent"] == "PAYMENT"
    assert interrupt_data["message"] == "Approval required for PAYMENT"
    assert interrupt_data["extracted_data"] == {
        "sale_id": 1,
        "amount": 100
    }


def test_restock_intent():
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}
    result = business_graph.invoke(
        {
            "raw_input": "Restock 10 Parle-G biscuits",
            "input_type": "text",
            "extracted_data": {
                "product_id": 1,
                "quantity": 10,
                "unit_cost": 8
            },
            "approved": False
        },
        config=config
    )

    assert result["intent"] == "RESTOCK"
    assert result["status"] == "VALIDATION_PASSED"
    assert "__interrupt__" in result
    assert len(result["__interrupt__"]) == 1

    interrupt_data = result["__interrupt__"][0].value
    assert interrupt_data["intent"] == "RESTOCK"
    assert interrupt_data["message"] == "Approval required for RESTOCK"
    assert interrupt_data["extracted_data"] == {
        "product_id": 1,
        "quantity": 10,
        "unit_cost": 8
    }

def test_restock_missing_unit_cost():
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}

    result = business_graph.invoke(
        {
            "raw_input": "Restock 5 Parle-G packets",
            "input_type": "text",
            "extracted_data": {
                "product_id": 1,
                "quantity": 5
            },
            "approved": False
        },
        config=config
    )

    assert result["intent"] == "RESTOCK"
    assert result["status"] == "VALIDATION_FAILED"
    assert "Unit cost is missing." in result["validation_errors"]
    assert "__interrupt__" not in result

if __name__ == "__main__":
    test_sale_intent()
    test_payment_intent()
    test_restock_intent()
    test_restock_missing_unit_cost()
    print("All business graph tests passed!")