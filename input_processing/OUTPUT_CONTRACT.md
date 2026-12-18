# Input Processing Output Contract

All voice, receipt OCR, and text inputs produce an `InputProcessingResult` (`input_processing/schemas.py`).

## Field Breakdown

- **Original input**: `copilot_payload.raw_input` / `extraction.original_text`
- **Transcribed / OCR text**: `voice_result.original_transcript` or `ocr_result.raw_text`
- **Canonical intent**: `extraction.intent` (`SALE`, `RESTOCK`, `PAYMENT`, `QUERY`, `UNKNOWN`)
- **Extracted entities**: `extraction.customer_name`, `extraction.supplier_name`, `extraction.items`, `extraction.payment`
- **Resolved numeric IDs**: `id_resolution.customer_match.resolved_id`, `id_resolution.product_matches[*].resolved_id`
- **Backend-ready `extracted_data`**: `copilot_payload.extracted_data` (compatible with `backend/app/schemas/copilot.py::CopilotRunRequest`)
- **Clarification requirements**: `needs_clarification` and `clarification_questions`

---

## Sample JSON Responses

### 1. Successful SALE Extraction

```json
{
  "source_type": "text",
  "voice_result": null,
  "ocr_result": null,
  "extraction": {
    "source_type": "text",
    "original_text": "Rahul ko 2 kg rice de do.",
    "intent": "SALE",
    "customer_name": "Rahul",
    "supplier_name": null,
    "items": [
      {
        "product_name": "rice",
        "quantity": "2",
        "unit": "kg",
        "unit_price": null,
        "unit_cost": null,
        "line_total": null,
        "confidence": 0.85,
        "uncertain_fields": []
      }
    ],
    "payment": {
      "amount": null,
      "payment_method": null,
      "is_credit": false,
      "sale_id": null,
      "confidence": 1.0,
      "uncertain_fields": []
    },
    "confidence": 0.85,
    "missing_fields": [],
    "ambiguous_fields": [],
    "needs_clarification": false,
    "clarification_questions": [],
    "raw_llm_output": {}
  },
  "id_resolution": {
    "customer_match": {
      "query_name": "Rahul",
      "status": "matched",
      "resolved_id": 1,
      "candidates": [{"entity_id": 1, "name": "Rahul", "match_score": 1.0, "extra": {}}],
      "reason": null
    },
    "product_matches": [
      {
        "query_name": "rice",
        "status": "matched",
        "resolved_id": 1,
        "candidates": [{"entity_id": 1, "name": "Rice", "match_score": 1.0, "extra": {}}],
        "reason": null
      }
    ],
    "unresolved_fields": [],
    "ambiguous_fields": [],
    "needs_clarification": false,
    "clarification_questions": []
  },
  "ready_for_copilot": true,
  "copilot_payload": {
    "raw_input": "Rahul ko 2 kg rice de do.",
    "input_type": "text",
    "extracted_data": {
      "product_id": 1,
      "quantity": 2,
      "customer_id": 1
    }
  },
  "needs_clarification": false,
  "clarification_questions": []
}
```

### 1b. Combined SALE + Partial PAYMENT (Requires Clarification)

```json
{
  "source_type": "text",
  "extraction": {
    "source_type": "text",
    "original_text": "Rahul ko 2 kg rice de do, usne ₹50 diye hain.",
    "intent": "SALE",
    "customer_name": "Rahul",
    "items": [
      {
        "product_name": "rice",
        "quantity": "2",
        "unit": "kg",
        "confidence": 0.85
      }
    ],
    "payment": {
      "amount": "50",
      "payment_method": null,
      "is_credit": false,
      "sale_id": null,
      "confidence": 0.85
    },
    "needs_clarification": false
  },
  "ready_for_copilot": false,
  "copilot_payload": null,
  "needs_clarification": true,
  "clarification_questions": [
    "Combined SALE and partial PAYMENT detected. Payment metadata is preserved in extraction.payment, but separate payment orchestration or clarification is required before execution."
  ]
}
```

### 2. Successful PAYMENT Extraction

```json
{
  "source_type": "text",
  "extraction": {
    "source_type": "text",
    "original_text": "Paid ₹10.00 cash for sale 5",
    "intent": "PAYMENT",
    "items": [],
    "payment": {
      "amount": "10.00",
      "payment_method": "cash",
      "is_credit": false,
      "sale_id": 5,
      "confidence": 0.85,
      "uncertain_fields": []
    },
    "needs_clarification": false,
    "clarification_questions": []
  },
  "ready_for_copilot": true,
  "copilot_payload": {
    "raw_input": "Paid ₹10.00 cash for sale 5",
    "input_type": "text",
    "extracted_data": {
      "sale_id": 5,
      "amount": 10.0,
      "payment_method": "cash"
    }
  },
  "needs_clarification": false,
  "clarification_questions": []
}
```

### 3. Successful RESTOCK Extraction (`RestockCreate` Schema)

```json
{
  "source_type": "text",
  "extraction": {
    "source_type": "text",
    "original_text": "Shop mein 20 kg rice stock karo at ₹45.50",
    "intent": "RESTOCK",
    "items": [
      {
        "product_name": "rice",
        "quantity": "20",
        "unit": "kg",
        "unit_cost": "45.50",
        "confidence": 0.85
      }
    ],
    "needs_clarification": false
  },
  "id_resolution": {
    "product_matches": [
      {
        "query_name": "rice",
        "status": "matched",
        "resolved_id": 1
      }
    ],
    "needs_clarification": false
  },
  "ready_for_copilot": true,
  "copilot_payload": {
    "raw_input": "Shop mein 20 kg rice stock karo at ₹45.50",
    "input_type": "text",
    "extracted_data": {
      "product_id": 1,
      "quantity": 20,
      "unit_cost": 45.5
    }
  },
  "needs_clarification": false,
  "clarification_questions": []
}
```

### 4. QUERY Intent (Pending LangGraph Compatibility Confirmation)

```json
{
  "source_type": "text",
  "extraction": {
    "source_type": "text",
    "original_text": "Kitna rice stock bacha hai?",
    "intent": "QUERY",
    "items": [{"product_name": "rice", "confidence": 0.75}],
    "needs_clarification": false
  },
  "ready_for_copilot": false,
  "copilot_payload": {
    "raw_input": "Kitna rice stock bacha hai?",
    "input_type": "text",
    "extracted_data": {
      "intent": "QUERY",
      "query_text": "Kitna rice stock bacha hai?"
    }
  },
  "needs_clarification": true,
  "clarification_questions": [
    "QUERY integration is pending compatibility confirmation with the LangGraph workflow."
  ]
}
```

### 5. UNKNOWN Intent

```json
{
  "source_type": "text",
  "extraction": {
    "source_type": "text",
    "original_text": "Hello, how are you?",
    "intent": "UNKNOWN",
    "needs_clarification": true,
    "clarification_questions": [
      "Could not determine business intent (SALE, RESTOCK, PAYMENT, or QUERY). Please clarify."
    ]
  },
  "ready_for_copilot": false,
  "copilot_payload": null,
  "needs_clarification": true,
  "clarification_questions": [
    "Could not determine business intent (SALE, RESTOCK, PAYMENT, or QUERY). Please clarify."
  ]
}
```

### 6. Unmatched Product/Customer Requiring Clarification

```json
{
  "source_type": "text",
  "extraction": {
    "original_text": "2 kg saffron de do",
    "intent": "SALE",
    "items": [{"product_name": "saffron", "quantity": "2", "unit": "kg"}]
  },
  "id_resolution": {
    "product_matches": [
      {
        "query_name": "saffron",
        "status": "not_found",
        "resolved_id": null,
        "reason": "No matching record found for 'saffron'."
      }
    ],
    "unresolved_fields": ["items[0].product_name"],
    "needs_clarification": true,
    "clarification_questions": [
      "Could not find product 'saffron'. Please confirm the product name."
    ]
  },
  "ready_for_copilot": false,
  "copilot_payload": null,
  "needs_clarification": true,
  "clarification_questions": [
    "Could not find product 'saffron'. Please confirm the product name."
  ]
}
```

### 7. Ambiguous Product/Customer Requiring Clarification

```json
{
  "source_type": "text",
  "id_resolution": {
    "product_matches": [
      {
        "query_name": "rice",
        "status": "ambiguous",
        "resolved_id": null,
        "candidates": [
          {"entity_id": 1, "name": "Basmati Rice", "match_score": 0.85},
          {"entity_id": 2, "name": "Brown Rice", "match_score": 0.85}
        ],
        "reason": "Multiple partial matches found for 'rice'."
      }
    ],
    "ambiguous_fields": ["items[0].product_name"],
    "needs_clarification": true,
    "clarification_questions": [
      "Multiple products match 'rice': Basmati Rice, Brown Rice. Which one did you mean?"
    ]
  },
  "ready_for_copilot": false,
  "copilot_payload": null,
  "needs_clarification": true,
  "clarification_questions": [
    "Multiple products match 'rice': Basmati Rice, Brown Rice. Which one did you mean?"
  ]
}
```

### 8. Receipt Containing Multiple Products

```json
{
  "source_type": "receipt_ocr",
  "extraction": {
    "source_type": "receipt_ocr",
    "original_text": "Rice 2 kg 100\nSugar 1 kg 45",
    "intent": "SALE",
    "items": [
      {"product_name": "Rice", "quantity": "2", "unit": "kg", "unit_cost": "100"},
      {"product_name": "Sugar", "quantity": "1", "unit": "kg", "unit_cost": "45"}
    ]
  },
  "ready_for_copilot": false,
  "copilot_payload": null,
  "needs_clarification": true,
  "clarification_questions": [
    "Detected 2 items. Current backend workflow supports one item per request; multi-item orchestration is required."
  ]
}
```

### 9. Low-Confidence Voice Transcription

```json
{
  "source_type": "voice",
  "voice_result": {
    "original_transcript": "Rahul ko 2 kg rice de do",
    "detected_languages": ["hi", "en"],
    "is_code_switched": true,
    "confidence": 0.42,
    "needs_clarification": true,
    "clarification_prompt": "Audio was unclear. Please confirm: 'Rahul ko 2 kg rice de do'"
  },
  "ready_for_copilot": false,
  "copilot_payload": null,
  "needs_clarification": true,
  "clarification_questions": [
    "Audio was unclear. Please confirm: 'Rahul ko 2 kg rice de do'"
  ]
}
```

### 10. Unclear Receipt OCR

```json
{
  "source_type": "receipt_ocr",
  "ocr_result": {
    "raw_text": "Ric 2 kg ???",
    "overall_confidence": 0.51,
    "unreadable_regions": ["Ric 2 kg ???"],
    "uncertain_fields": ["ocr_confidence"],
    "needs_clarification": true,
    "clarification_prompt": "Some receipt text has low OCR confidence. Please verify the extracted items."
  },
  "ready_for_copilot": false,
  "copilot_payload": null,
  "needs_clarification": true,
  "clarification_questions": [
    "Some receipt text has low OCR confidence. Please verify the extracted items."
  ]
}
```
