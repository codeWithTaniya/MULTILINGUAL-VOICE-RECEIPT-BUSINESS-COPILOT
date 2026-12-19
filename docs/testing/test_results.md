# Test Results

Date tested: 18-12-2026
Tester: soni
Branch: feature/soni-testing-docs

## Environment

- Soni's manual testing environment: Windows, Python 3.14, PowerShell
- Review verification environment: Windows, Python 3.13.17, PowerShell
- Local SQLite database. API started with `python -m uvicorn app.main:app`
- API tested through Swagger at http://127.0.0.1:8000/docs
- Windows blocked two compiled packages (xxhash, ormsgpack) on the test PC. Older prebuilt versions were installed (see README). This is an environment issue, not a project bug.

## Summary

| Item | Result |
|------|--------|
| Documented test cases | 20 |
| Passed | 17 |
| Partial | 3 (TC-13, TC-14, TC-19) |
| Failed | 0 |
| Automated tests | 10 checks passed: 9 pytest tests and 1 standalone approval-pause check |

Details and exact responses are in test_cases.md.

## Results by test case

| ID | Scenario | Result |
|----|----------|--------|
| TC-01 | Successful sale | Pass |
| TC-02 | Sale with partial payment | Pass |
| TC-03 | Sale with full payment | Pass |
| TC-04 | Payment against an existing balance | Pass |
| TC-05 | Multiple payments for one customer | Pass |
| TC-06 | Restocking products | Pass |
| TC-07 | Inventory reduction after a sale | Pass |
| TC-08 | Insufficient stock | Pass |
| TC-09 | Unknown product | Pass |
| TC-10 | Unknown customer | Pass |
| TC-11 | Missing quantity | Pass |
| TC-12 | Missing payment amount | Pass |
| TC-13 | Invalid quantity | Partial |
| TC-14 | Invalid payment amount | Partial |
| TC-15 | Approval-required transaction | Pass |
| TC-16 | Approved transaction | Pass |
| TC-17 | Rejected transaction | Pass |
| TC-18 | Transaction history | Pass |
| TC-19 | Duplicate transaction submission | Part A pass; Part B observation requiring a product decision |
| TC-20 | Incorrect or incomplete input | Pass |

## Not tested yet / known limitations

- The 37 commands in docs/sample_data/voice_commands.md have not been run through POST /copilot/run yet.
- Intent detection uses English keywords only, so Hindi and Hinglish commands may return UNKNOWN.
- The backend has no voice or receipt-image processing yet.
- The products API has create and list only, with no edit or delete.
- The QUERY intent (balance and stock questions) was not tested through the copilot.
- Negative quantities and amounts were not tested separately (same rule as 0).