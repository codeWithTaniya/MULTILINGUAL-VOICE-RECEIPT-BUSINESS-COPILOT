# Bug Reports

## BUG-01: Same sale submitted twice creates two sales (possible issue, needs Taniya's decision)

- **What I was trying to do:** check whether the API protects against duplicate sales (test case TC-19).
- **Steps to reproduce:**
  1. Start the API and open http://127.0.0.1:8000/docs
  2. Send `POST /sales/` with `{"customer_id": null, "items": [{"product_id": 1, "quantity": 1}]}`
  3. Send exactly the same request a second time
- **Expected result:** the second request is rejected as a duplicate, or the team confirms that repeated identical sales are allowed.
- **Actual result:** two separate sales were created (ids 5 and 6). The duplicate sale added 10.00 and reduced stock a second time. No warning was shown.
- **Evidence:** Swagger responses for sale ids 5 and 6.
- **Impact:** a double click or a network retry could record a sale twice and reduce stock twice.
- **Status:** Open. Reported to Taniya. Not fixed by the tester. Possible ideas for the team: a duplicate-request check or a confirmation step.

## Observations (not bugs)

- **OBS-01:** intent detection uses English keywords only. Hindi and Hinglish commands may return UNKNOWN. Still to be verified with the commands in docs/sample_data/voice_commands.md.
- **OBS-02:** the products API has create and list only, with no edit or delete.
- **OBS-03:** on the tester's Windows PC, Application Control blocked the pinned versions xxhash 4.1.0 and ormsgpack 1.13.1 ("DLL load failed"). The workaround is in the README. This is an environment issue, not a code bug.
## BUG-01 clarification (requested in review)

- **Request used:** `POST /sales/` with `{"customer_id": null, "items": [{"product_id": 1, "quantity": 1}]}`, sent twice, identical.
- **When it happens:** only after repeating the same request. A single request creates exactly one sale.
- **Scope tested:** `POST /sales/` in Swagger only. Sending the same `POST /copilot/run` request twice was not tested.
- **Related:** approving the same copilot thread twice is blocked correctly (TC-19 Part A).
- **Note:** an identical repeat can be a legitimate sale, so this may be intended behaviour. Decision left to Taniya.
