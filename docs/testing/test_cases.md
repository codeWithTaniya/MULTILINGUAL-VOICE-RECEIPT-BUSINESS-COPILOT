# Test Cases

How to test: start the server (`python -m uvicorn app.main:app --reload`), open http://127.0.0.1:8000/docs and try each request.
Status values: Pending means not tested yet.

| ID | Scenario | Input | Expected result | Actual result | Pass/Fail | Notes |
|----|----------|-------|-----------------|---------------|-----------|-------|
| TC-01 | Successful sale | `POST /sales/` with `{"customer_id": null, "items": [{"product_id": 1, "quantity": 2}]}` (product 1 exists with enough stock) | 200. total_amount = selling price x 2. One item line. SALE entry appears in `GET /transactions/` | Not run yet | Pending | |
| TC-02 | Sale with partial payment | `POST /payments/` with `{"sale_id": S, "amount": less than sale total, "payment_method": "cash"}` | 200. `GET /payments/sale/S/balance` shows remaining_amount = total minus amount | Not run yet | Pending | Payment is a separate step after the sale |
| TC-03 | Sale with full payment | `POST /payments/` with amount equal to the sale total | 200. remaining_amount is 0 | Not run yet | Pending | |
| TC-04 | Payment against an existing balance | Sale already has a partial payment; `POST /payments/` with an amount not above the remaining balance | 200. paid_amount increases by that amount | Not run yet | Pending | |
| TC-05 | Multiple payments for one customer | Customer has two sales; pay each one; then `GET /payments/customer/C/balance` | total_udhaar = total_sales minus total_paid | Not run yet | Pending | Create the customer first with `POST /customers/` |
| TC-06 | Restocking products | `POST /restocks/` with `{"product_id": 1, "quantity": 5, "unit_cost": 7}` | 200. Stock increases by 5. RESTOCK transaction amount is 35.00 | Not run yet | Pending | |
| TC-07 | Inventory reduction after a sale | Check stock in `GET /products/`, make a sale of 2, check again | Stock is exactly 2 lower | Not run yet | Pending | |
| TC-08 | Insufficient stock | `POST /sales/` with quantity higher than the available stock | 400 "Insufficient stock for" the product name. Stock unchanged | Not run yet | Pending | |
| TC-09 | Unknown product | `POST /sales/` with product_id 9999 | 404 "Product 9999 not found" | Not run yet | Pending | |
| TC-10 | Unknown customer | `POST /sales/` with customer_id 9999 | 404 "Customer not found" | Not run yet | Pending | |
| TC-11 | Missing quantity | `POST /sales/` with `{"items": [{"product_id": 1}]}` | 422 validation error saying quantity is required. No sale created | Not run yet | Pending | |
| TC-12 | Missing payment amount | `POST /payments/` with `{"sale_id": 1, "payment_method": "cash"}` | 422 validation error saying amount is required | Not run yet | Pending | |
| TC-13 | Invalid quantity | `POST /sales/` with quantity 0, then -3 | 422 for both (quantity must be above 0). Stock unchanged | Not run yet | Pending | |
| TC-14 | Invalid payment amount | (a) `POST /payments/` with amount 0 or -5. (b) amount larger than the remaining balance | (a) 422. (b) 400 "Payment exceeds outstanding amount" | Not run yet | Pending | |
| TC-15 | Approval-required transaction | `POST /copilot/run` with raw_input "Sell 2 Parle-G packets" and extracted_data `{"product_id": 1, "quantity": 2}` | status PENDING_APPROVAL, requires_approval true, a thread_id is returned. Nothing saved yet | Workflow paused for approval | Pass | Automated: test_api_and_approval.py and test_approval_pause.py |
| TC-16 | Approved transaction | `POST /copilot/approve` with that thread_id and `"approved": true` | status COMPLETED. Sale, stock and transaction are saved | Status COMPLETED; stock, sale and transaction records verified | Pass | Automated: test_approved_sale_updates_stock_and_records |
| TC-17 | Rejected transaction | `POST /copilot/approve` with `"approved": false` | status REJECTED, no execution_result, nothing saved | Status REJECTED; no execution_result | Pass | Automated: test_approval_pause.py |
| TC-18 | Transaction history | After a sale, payment and restock, call `GET /transactions/` | List of SALE, PAYMENT and RESTOCK entries, newest first | Not run yet | Pending | |
| TC-19 | Duplicate transaction submission | Approve the same thread_id twice | Second call returns 400 "Workflow thread is not awaiting approval" | Not run yet | Pending | Also try sending the same `POST /sales/` twice. No duplicate protection was seen in the code. If two sales are created, report it as a possible bug |
| TC-20 | Incorrect or incomplete input | `POST /copilot/run` with raw_input "Tell me a joke" and empty extracted_data | intent UNKNOWN, status VALIDATION_FAILED, requires_approval false, error "Could not identify the business operation." | Matches expected | Pass | Automated: test_unknown_intent_is_reported_and_not_approved |
