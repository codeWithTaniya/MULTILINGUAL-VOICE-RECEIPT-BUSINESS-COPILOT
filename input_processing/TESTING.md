# Input Processing Testing Guide

## Unit Tests (Default, Offline, No Model Downloads)

Run the full unit test suite:

```powershell
.venv\Scripts\python.exe -m pytest tests/ -q
```

### What Uses Real Code vs. Mocks

- **`tests/test_input_processing.py`**:
  - **Real**: `detect_intent`, `extract_from_text`, `extract_from_ocr_result`, `resolve_extraction_ids` (against an isolated in-memory SQLite DB), `build_copilot_payload`, `process_text_input`, `process_voice_input`, and `run_receipt_ocr` image loading.
  - **Mocked**: `ocr_engine` in `test_ocr_multi_item_and_uncertainty` (returns deterministic OCR tuples without downloading RapidOCR models); `VoiceTranscriptionResult` in `test_voice_integration_low_confidence`.
- **`tests/test_voice_processing.py`**:
  - **Real**: `validate_audio_input`, `validate_audio_content` (using `PyAV` on generated WAV bytes, corrupt bytes, and non-audio PNG bytes), `prepare_audio_stream`, `temporary_audio_file`.
  - **Mocked**: `_MockWhisperModel` in transcription tests; `validate_audio_content` is monkeypatched in extension/helper tests that pass dummy `b"fake-..."` bytes.

---

## Optional Real Integration Tests (`@pytest.mark.integration`)

Real integration tests for **Faster-Whisper** (`test_real_faster_whisper_integration`) and **RapidOCR** (`test_real_rapidocr_integration`) are skipped by default so normal unit test runs never download models or require network access.

### How to Enable and Run

```powershell
$env:RUN_REAL_INTEGRATION_TESTS="1"
.venv\Scripts\python.exe -m pytest tests/test_input_processing.py -m integration -v
```

### Model Downloads

- Running with `RUN_REAL_INTEGRATION_TESTS=1` may download Faster-Whisper and RapidOCR model weights on first run if they are not already cached locally.
